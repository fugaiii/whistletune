#!/usr/bin/env bash
# Has Mozilla sign the Firefox extension, so that Firefox keeps it after a restart. It doesn't get a public page there.
# Only needed when something in extension/ changes: raise "version" in both manifests, run this, then commit
# extension/whistletune-firefox.xpi. (Mozilla signs each version number only once.)
# Needs npm, and Mozilla API keys in the file below (https://addons.mozilla.org/developers/addon/api/key/).
set -euo pipefail
KEYS="${WHISTLETUNE_MOZILLA_KEYS:-$HOME/.local/share/petaltime-mozilla-keys/keys.env}"
WEB_EXT=web-ext@10.9.0
cd "$(dirname "${BASH_SOURCE[0]}")/../extension"
value() { sed -n "s/^$1=[[:space:]]*//p" "$KEYS" 2>/dev/null | tr -d "[:space:]\"'"; }
WEB_EXT_API_KEY=$(value WEB_EXT_API_KEY) WEB_EXT_API_SECRET=$(value WEB_EXT_API_SECRET)
[[ -n $WEB_EXT_API_KEY && -n $WEB_EXT_API_SECRET ]] || { echo "Put your Mozilla API keys in $KEYS first."; exit 1; }
export WEB_EXT_API_KEY WEB_EXT_API_SECRET # not as options: those show up in the process list

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
mkdir "$TMP/src" "$TMP/out"
cp -r ./*.js popup.html popup.css icons "$TMP/src/"
cp manifest.firefox.json "$TMP/src/manifest.json"
export npm_config_cache="$TMP/npm" npm_config_ignore_scripts=true npm_config_update_notifier=false
npx --yes "$WEB_EXT" lint --source-dir "$TMP/src" --self-hosted
npx --yes "$WEB_EXT" sign --source-dir "$TMP/src" --artifacts-dir "$TMP/out" --channel unlisted --no-input
signed=("$TMP"/out/*.xpi)
python3 -I - "${signed[0]}" <<'PY'
import sys, zipfile
if "META-INF/mozilla.rsa" not in zipfile.ZipFile(sys.argv[1]).namelist():
    sys.exit("Mozilla's file isn't signed?")
PY
install -m644 "${signed[0]}" whistletune-firefox.xpi
echo "Signed: extension/whistletune-firefox.xpi"
