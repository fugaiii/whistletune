#!/usr/bin/env bash
# Builds everything for a release page into dist/, and the unpacked extensions into build/.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
VERSION=$(sed -n 's/^VERSION = "\(.*\)"$/\1/p' src/whistletune/__init__.py)
rm -rf dist build
mkdir dist build
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

mkdir "$TMP/whistletune"
cp -r src packaging LICENSE README.md PRIVACY.md CHANGELOG.md "$TMP/whistletune/"
find "$TMP" -name __pycache__ -prune -exec rm -rf {} +
tar -czf dist/whistletune.tar.gz --owner=0 --group=0 -C "$TMP" whistletune
cp packaging/install.sh dist/install.sh

for browser in firefox chromium; do
  mkdir "build/$browser"
  cp -r extension/*.js extension/popup.html extension/popup.css extension/icons "build/$browser/"
  cp "extension/manifest.$browser.json" "build/$browser/manifest.json"
done

python3 -I - build/chromium dist/whistletune-chromium.zip <<'PY'
import sys, zipfile
from pathlib import Path
root = Path(sys.argv[1])
with zipfile.ZipFile(sys.argv[2], "w", zipfile.ZIP_DEFLATED) as archive:
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        archive.write(path, path.relative_to(root))
PY

# Firefox only keeps extensions that Mozilla signed: see sign.sh. The list is what Firefox checks for newer versions.
cp extension/whistletune-firefox.xpi dist/
python3 -I - "$VERSION" dist/whistletune-firefox.xpi > dist/firefox-updates.json <<'PY'
import hashlib, json, sys, zipfile
from pathlib import Path
version, xpi = sys.argv[1:]
manifest = json.loads(zipfile.ZipFile(xpi).read("manifest.json"))
gecko = manifest["browser_specific_settings"]["gecko"]
print(json.dumps({"addons": {gecko["id"]: {"updates": [{
    "version": manifest["version"],
    "update_link": f"https://github.com/fugaiii/whistletune/releases/download/v{version}/whistletune-firefox.xpi",
    "update_hash": "sha256:" + hashlib.sha256(Path(xpi).read_bytes()).hexdigest(),
    "applications": {"gecko": {"strict_min_version": gecko["strict_min_version"]}}}]}}}, indent=2))
PY
echo "Built version $VERSION:"
ls dist
