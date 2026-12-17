#!/usr/bin/env bash
# Build the distributable zip of this skill: SKILL.md, references, scripts, README and demo/.
#   bash scripts/make_zip.sh [demo_dir] [out_dir]
# demo_dir (optional) holds demo.mp4 and stills to ship in demo/.
set -euo pipefail
SKILL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
DEMO="${1:-}"
OUT="${2:-$PWD}"
VERSION="$(date +%Y.%m.%d)"
STAGE="$(mktemp -d)/toon-explainer"
mkdir -p "$STAGE"
cp -r "$SKILL_DIR/SKILL.md" "$SKILL_DIR/README.md" "$SKILL_DIR/references" "$SKILL_DIR/scripts" "$STAGE/"
find "$STAGE" -name '__pycache__' -prune -exec rm -rf {} +
if [ -n "$DEMO" ] && [ -d "$DEMO" ]; then
  mkdir -p "$STAGE/demo" && cp -r "$DEMO"/. "$STAGE/demo/"
fi
echo "$VERSION" > "$STAGE/VERSION"
mkdir -p "$OUT"
ZIP="$OUT/toon-explainer-$VERSION.zip"
rm -f "$ZIP"
(cd "$(dirname "$STAGE")" && zip -qr "$ZIP" toon-explainer)
echo "$ZIP"
unzip -l "$ZIP" | tail -1
