#!/usr/bin/env bash
set -euo pipefail
cd "$1"
sha256sum -c "$2"
cat b55h54b_geometry_4sources.sqlite.zst.0[0-9].bin | zstd -dc > b55h54b_geometry.sqlite
printf '%s  %s\n' 39a4aaeaac163b9fba082152e2558964f35ca76b66d2cf13549f9e46e90262b0 b55h54b_geometry.sqlite | sha256sum -c -
