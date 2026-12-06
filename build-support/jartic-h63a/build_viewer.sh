#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
upstream=$(realpath "$1"); root=$(realpath "$2")
cd "$upstream/viewer"
test "$(git hash-object src/regulation.ts)" = 7a6097407236d6c17ee747b019b3ecb665d993d3
cp "$here"/{index.html,cb6-entry.ts,camera-sync.ts} .
# Sprite assets must be supplied from the approved upstream sprite, not regenerated.
for f in sprite.json sprite.png sprite@2x.json sprite@2x.png; do test -s "public/$f"; done
npm ci
printf 'export default {base:"/",build:{outDir:"cb6-dist"}}\n' > cb6-vite.config.mjs
npx vite build --config cb6-vite.config.mjs
mkdir -p "$root/android/app/src/main/assets/jartic"
cp -a cb6-dist/. "$root/android/app/src/main/assets/jartic/"
