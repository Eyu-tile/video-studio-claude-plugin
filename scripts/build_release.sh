#!/usr/bin/env bash
# Build a Video Studio release: dist/video-studio-<version>.zip + dist/SHA256SUMS
#
#   scripts/build_release.sh                       gate + zip of the committed tree (HEAD)
#   scripts/build_release.sh --denylist FILE       also fail on client names etc. (keep FILE outside the repo)
#
# The zip holds only what a buyer needs (marketplace, plugin, docs, examples, licence and notices),
# taken from git so uncommitted or ignored files can never leak into a release. Buyers install it with
#   claude plugin marketplace add /path/to/video-studio-<version>
#   claude plugin install video-studio@video-studio-marketplace
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
deny=()
while [ $# -gt 0 ]; do
  case "$1" in
    --denylist) deny=(--denylist "$2"); shift 2 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done
[ -z "$(git status --porcelain -- .claude-plugin plugins docs examples LICENSE README.md CHANGELOG.md SECURITY.md SUPPORT.md)" ] \
  || { echo "uncommitted changes in release paths; commit them first" >&2; exit 1; }
python3 scripts/check_release.py "${deny[@]}"
ver="$(python3 -c "import json;print(json.load(open('plugins/video-studio/.claude-plugin/plugin.json'))['version'])")"
name="video-studio-$ver"
mkdir -p dist
rm -f "dist/$name.zip"
git archive --format=zip --prefix="$name/" -o "dist/$name.zip" HEAD \
  .claude-plugin plugins docs examples LICENSE README.md CHANGELOG.md SECURITY.md SUPPORT.md
( cd dist && sha256sum "$name.zip" > SHA256SUMS && cat SHA256SUMS )
echo "built dist/$name.zip ($(du -h "dist/$name.zip" | cut -f1)); commit $(git rev-parse --short HEAD)"
