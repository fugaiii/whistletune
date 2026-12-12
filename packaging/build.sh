#!/usr/bin/env bash
# Builds everything for a release page into dist/.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
VERSION=$(sed -n 's/^VERSION = "\(.*\)"$/\1/p' src/whistletune/__init__.py)
rm -rf dist
mkdir dist
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

mkdir "$TMP/whistletune"
cp -r src packaging LICENSE README.md PRIVACY.md CHANGELOG.md "$TMP/whistletune/"
find "$TMP" -name __pycache__ -prune -exec rm -rf {} +
tar -czf dist/whistletune.tar.gz --owner=0 --group=0 -C "$TMP" whistletune
cp packaging/install.sh dist/install.sh

for browser in firefox chromium; do
  mkdir "$TMP/$browser"
  cp -r extension/*.js extension/popup.html extension/popup.css extension/icons "$TMP/$browser/"
  cp "extension/manifest.$browser.json" "$TMP/$browser/manifest.json"
  python3 -I - "$TMP/$browser" "dist/whistletune-$browser.zip" <<'PY'
import sys, zipfile
from pathlib import Path
root = Path(sys.argv[1])
with zipfile.ZipFile(sys.argv[2], "w", zipfile.ZIP_DEFLATED) as archive:
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        archive.write(path, path.relative_to(root))
PY
done
echo "Built version $VERSION:"
ls dist
