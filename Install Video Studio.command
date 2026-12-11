#!/usr/bin/env bash
# macOS: double-click to install Video Studio (if macOS blocks it: right-click → Open → Open).
cd "$(dirname "$0")" || exit 1
bash install/install.sh "$@"
rc=$?
echo
if [ -t 0 ]; then read -r -p "Press Return to close this window."; fi
exit $rc
