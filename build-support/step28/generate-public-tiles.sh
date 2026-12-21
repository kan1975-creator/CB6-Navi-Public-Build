#!/usr/bin/env bash
set -euo pipefail
root="${1:?output directory required}"
mkdir -p "$root/data"
root="$(realpath "$root")"
curl -fL --retry 2 https://download.geofabrik.de/asia/japan/hokkaido-latest.osm.pbf -o "$root/data/hokkaido.osm.pbf"
docker pull ghcr.io/valhalla/valhalla:latest
docker image inspect ghcr.io/valhalla/valhalla:latest --format '{{json .RepoDigests}}' > "$root/image-digest.txt"
sha256sum "$root/data/hokkaido.osm.pbf" > "$root/osm.sha256"
docker run --rm --entrypoint /bin/bash -v "$root/data:/data" ghcr.io/valhalla/valhalla:latest -ec 'valhalla_build_config --mjolnir-tile-dir /data/tiles --mjolnir-tile-extract /data/tiles.tar --mjolnir-concurrency 1 > /data/config.json; valhalla_build_tiles -c /data/config.json /data/hokkaido.osm.pbf'
# Raw upstream tiles only; not a fare-audited Android runtime.
test -n "$(find "$root/data/tiles" -name '*.gph' -print -quit)"
