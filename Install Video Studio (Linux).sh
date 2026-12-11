#!/usr/bin/env bash
# Linux: run this file (or: bash "Install Video Studio (Linux).sh") to install Video Studio.
cd "$(dirname "$0")" || exit 1
bash install/install.sh "$@"
rc=$?
if [ -t 0 ]; then read -r -p "Press Enter to close."; fi
exit $rc
