#!/usr/bin/env bash
# Installs Whistletune for the current user only. No root needed, nothing outside your home folder changes.
# Running it again updates it. It doesn't share anything: you decide that in "whistletune setup".
set -euo pipefail
REPO=https://github.com/fugaiii/whistletune
LIB="$HOME/.local/lib/whistletune"
BIN="$HOME/.local/bin/whistletune"
UNITS="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"

[[ $(uname -s) == Linux ]] || { echo "Whistletune only works on Linux for now."; exit 1; }
[[ $EUID -ne 0 ]] || { echo "Please run this as your normal user, without sudo."; exit 1; }
python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null || { echo "Whistletune needs Python 3.11 or newer."; exit 1; }

SOURCE=""
if [[ -n ${BASH_SOURCE[0]:-} && -f ${BASH_SOURCE[0]} ]]; then
  SOURCE=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
fi
if [[ -z $SOURCE || ! -d $SOURCE/src/whistletune ]]; then
  TMP=$(mktemp -d)
  trap 'rm -rf "$TMP"' EXIT
  echo "Downloading Whistletune..."
  curl -fsSL "$REPO/releases/latest/download/whistletune.tar.gz" | tar -xz -C "$TMP"
  SOURCE="$TMP/whistletune"
fi

rm -rf "$LIB.new"
mkdir -p "$LIB.new" "$(dirname "$BIN")" "$UNITS"
cp -r "$SOURCE/src/whistletune" "$LIB.new/"
find "$LIB.new" -name __pycache__ -prune -exec rm -rf {} +
install -m755 "$SOURCE/packaging/uninstall.sh" "$LIB.new/uninstall.sh"
rm -rf "$LIB"
mv "$LIB.new" "$LIB"

cat > "$BIN" <<'RUN'
#!/bin/sh
PYTHONPATH="$HOME/.local/lib/whistletune" exec python3 -P -m whistletune "$@"
RUN
chmod 755 "$BIN"

if command -v systemctl >/dev/null && systemctl --user show-environment >/dev/null 2>&1; then
  install -m644 "$SOURCE/packaging/whistletune.service" "$UNITS/whistletune.service"
  systemctl --user daemon-reload
  systemctl --user enable --quiet whistletune.service
  systemctl --user restart whistletune.service
else
  echo "systemd isn't available, so Whistletune won't start by itself. Start it with: whistletune run"
fi

echo "Installed: $("$BIN" --version)"
case ":$PATH:" in
  *":$HOME/.local/bin:"*) COMMAND=whistletune ;;
  *) COMMAND=$BIN ;;
esac
echo
echo "Two steps left:"
echo "  1. Run:  $COMMAND setup"
echo "  2. Add the browser extension: $REPO#2-add-the-browser-extension"
