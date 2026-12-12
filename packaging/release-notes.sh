#!/usr/bin/env bash
# Prints the newest part of CHANGELOG.md for the release page. Usage: release-notes.sh 0.1.0
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
notes=$(awk -v version="$1" '/^## /{on = ($2 == version); next} on' CHANGELOG.md)
[[ -n ${notes//[[:space:]]/} ]] || { echo "CHANGELOG.md says nothing about $1" >&2; exit 1; }
printf '## What'\''s new\n%s\n\nNew here? Start with the [README](https://github.com/fugaiii/whistletune#readme). To update, run the install line from there again.\n' "$notes"
