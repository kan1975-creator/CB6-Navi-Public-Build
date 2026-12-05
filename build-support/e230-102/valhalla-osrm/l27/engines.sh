#!/usr/bin/env bash
set -euo pipefail
base=$(cd "$(dirname "$0")" && pwd)
work=$1
cd "$work"
python3 "$base/relation_export.py" relations.sqlite relations.osm
echo '12b4bb42cddf3899f9ed429e58c4a88338a41ebd971c40fa8faf362483e433a7  relations.osm' | sha256sum -c -
python3 "$base/statewide_input.py" roads/b55h54b_geometry.sqlite - relations.osm | osmium cat -F osm - -o full.osm.pbf
python3 - "original-config.json" <<'PY'
import sys,json
from pathlib import Path
c=json.loads(Path(sys.argv[1]).read_text())
c['mjolnir']['tile_dir']=str(Path('tiles').resolve())
Path('config.json').write_text(json.dumps(c))
PY
python3 - <<'PY'
import zipfile
from pathlib import Path
for archive,names in [('compiled.zip',('osrmhost','readall')),('valhalla.zip',('tilehost',))]:
    with zipfile.ZipFile(archive) as z:
        for name in names:
            matches=[p for p in z.namelist() if Path(p).name==name]
            if len(matches)!=1:raise SystemExit('Missing or ambiguous executable '+name)
            dest=Path(name)
            dest.write_bytes(z.read(matches[0]))
            dest.chmod(0o700)
PY
git init --quiet osrm-src
git -C osrm-src remote add origin https://github.com/Project-OSRM/osrm-backend.git
git -C osrm-src fetch --depth=1 origin 4f3ee609ec1af40eb1f445c6706cfa5beb04c990
git -C osrm-src checkout --quiet FETCH_HEAD -- profiles
./tilehost "$work/config.json" "$work/full.osm.pbf"
./readall "$work/tiles" > edges.csv
CB6_OSRM_EVIDENCE="$work/raw.csv" ./osrmhost "$work/full.osm.pbf" "$work/osrm-src/profiles/car.lua"
python3 "$base/map_osrm.py" full.osrm.nbg_nodes raw.csv calls.csv
python3 "$base/join_graph.py" roads/b55h54b_geometry.sqlite inventory.sqlite "$base/../../e905/b55/final_members.csv.gz" edges.csv calls.csv inherited.csv result
