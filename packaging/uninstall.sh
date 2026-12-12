#!/usr/bin/env bash
# Removes Whistletune. Add --purge to delete your settings as well.
set -euo pipefail
CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}"
STATE="${XDG_STATE_HOME:-$HOME/.local/state}"
if command -v systemctl >/dev/null; then
  systemctl --user disable --now --quiet whistletune.service 2>/dev/null || true
fi
rm -f "$CONFIG/systemd/user/whistletune.service" "$HOME/.local/bin/whistletune"
if command -v systemctl >/dev/null; then systemctl --user daemon-reload 2>/dev/null || true; fi
rm -rf "$HOME/.local/lib/whistletune"
if [[ ${1:-} == --purge ]]; then
  rm -rf "$CONFIG/whistletune" "$STATE/whistletune"
  echo "Whistletune and its settings are gone."
else
  echo "Whistletune is gone. Your settings are still in $CONFIG/whistletune (use --purge to delete them too)."
fi
echo "Remove the extension in your browser's add-ons page. If you don't need your Discord application any more,"
echo "delete it at https://discord.com/developers/applications"
