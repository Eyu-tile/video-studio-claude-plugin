#!/usr/bin/env bash
# Build a Video Studio release: dist/video-studio-<version>.zip + dist/SHA256SUMS
#
#   scripts/build_release.sh                       gate + zip of the committed tree (HEAD)
#   scripts/build_release.sh --denylist FILE       also fail on client names etc. (keep FILE outside the repo)
#   scripts/build_release.sh --license FILE        licence settings for this release (JSON like
#                                                  plugins/video-studio/defaults/license.json: provider, product_id,
#                                                  store_url); written into the zip only, the repo keeps licensing off
#
# The zip holds only what a buyer needs (installers, marketplace, plugin, docs, examples, licence and notices),
# taken from git so uncommitted or ignored files can never leak into a release. Buyers unzip it and
# double-click "Install Video Studio" (see START HERE.md).
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
deny=()
lic=""
while [ $# -gt 0 ]; do
  case "$1" in
    --denylist) deny=(--denylist "$2"); shift 2 ;;
    --license) lic="$2"; shift 2 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done
[ -z "$(git status --porcelain -- .claude-plugin plugins docs examples install LICENSE README.md CHANGELOG.md SECURITY.md SUPPORT.md PRIVACY.md "START HERE.md" "Install Video Studio.command" "Install Video Studio.bat" "Install Video Studio (Linux).sh")" ] \
  || { echo "uncommitted changes in release paths; commit them first" >&2; exit 1; }
python3 scripts/check_release.py "${deny[@]}"
ver="$(python3 -c "import json;print(json.load(open('plugins/video-studio/.claude-plugin/plugin.json'))['version'])")"
name="video-studio-$ver"
mkdir -p dist
rm -f "dist/$name.zip"
git archive --format=zip --prefix="$name/" -o "dist/$name.zip" HEAD \
  .claude-plugin plugins docs examples install LICENSE README.md CHANGELOG.md SECURITY.md SUPPORT.md PRIVACY.md \
  "START HERE.md" "Install Video Studio.command" "Install Video Studio.bat" "Install Video Studio (Linux).sh"
if [ -n "$lic" ]; then
  python3 - "$lic" "dist/$name.zip" "$name/plugins/video-studio/defaults/license.json" <<'PY'
import json, sys, zipfile, shutil
src, zp, member = sys.argv[1:]
cfg = json.load(open(src))
if cfg.get("provider") not in ("lemonsqueezy", "gumroad"):
    sys.exit("--license: provider must be lemonsqueezy or gumroad")
if cfg["provider"] == "gumroad" and not cfg.get("product_id"):
    sys.exit("--license: gumroad needs product_id")
tmp = zp + ".tmp"
with zipfile.ZipFile(zp) as zi, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        data = zi.read(it.filename)
        if it.filename == member:
            base = json.loads(data)
            base.update({k: v for k, v in cfg.items() if not k.startswith("_")})
            base.pop("_comment", None)
            data = (json.dumps(base, indent=2) + "\n").encode()
        zo.writestr(it, data)
shutil.move(tmp, zp)
print(f"licence: {cfg['provider']} product {cfg.get('product_id') or '(any)'} written into the zip")
PY
fi
( cd dist && sha256sum "$name.zip" > SHA256SUMS && cat SHA256SUMS )
echo "built dist/$name.zip ($(du -h "dist/$name.zip" | cut -f1)); commit $(git rev-parse --short HEAD)"
