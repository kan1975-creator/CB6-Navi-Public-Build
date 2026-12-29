#!/usr/bin/env bash
# Apply to a disposable assembled Step93A tree. No Gradle task, installation or release.
set -euo pipefail
source_dir=$(cd "$(dirname "$0")/.." && pwd)
product=$(realpath "${1:?assembled Step93A source root}")
transfer=$(realpath "${2:?Step28 transfer.zip}")
test ! -e "$product/.cb6-step100"
app=android/app/src/main/java/app/organicmaps
test -f "$product/$app/Cb6Runtime.java"
test -f "$product/$app/Cb6TrafficArchive.java"
test -f "$product/android/app/build.gradle"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
mkdir -p "$stage"/{step99,step100} "$stage/$app" "$stage/android/sdk/src/main/java/app/organicmaps/sdk/routing"
ctl=android/sdk/src/main/java/app/organicmaps/sdk/routing/RoutingController.java
cp "$product/$ctl" "$stage/$ctl"
cp "$product/android/app/build.gradle" "$stage/android/app/"
for n in MwmActivity Cb6Runtime Cb6TrafficArchive Cb6Engine Cb6EtaCache Cb6TrafficRequest; do
  cp "$product/$app/$n.java" "$stage/$app/"
done
cp "$source_dir"/step99/{prepare_comparison.py,apply99.py} "$stage/step99/"
cp "$source_dir"/step100/{generate.py,Overlay.template,apply100.py} "$stage/step100/"
cp "$source_dir"/traffic/Cb6{Panel98,TrafficLabel98,Orbis97,Incident97,TomTomFree}.java "$stage/$app/"
cp "$source_dir"/step99/Cb6Status99.java "$source_dir"/step100/Cb6{Refresh100,Auto100}.java "$stage/$app/"
ln -s "$transfer" "$stage/step100/transfer.zip"
cd "$stage"
(cd step100 && python3 generate.py)
cp step100/Cb6Hierarchy100.java "$app/"
curl -fsSL --retry 2 https://raw.githubusercontent.com/mapbox/vector-tile-spec/master/2.1/vector_tile.proto -o vector_tile.proto
test "$(git hash-object vector_tile.proto)" = ef3d870421398df47d7f72338881ecf9c155a4c2
base=https://repo.maven.apache.org/maven2/com/google/protobuf
curl -fsSL --retry 2 "$base/protoc/3.25.5/protoc-3.25.5-linux-x86_64.exe" -o protoc
chmod +x protoc
./protoc --java_out=lite:android/app/src/main/java vector_tile.proto
test ! -f "$product/android/app/src/main/java/vector_tile/VectorTile.java"
python3 step99/apply99.py "$app"
python3 step100/apply100.py .
python3 - "$app" <<'PY'
import sys
from pathlib import Path
p=Path(sys.argv[1])
engine=(p/'Cb6Engine.java').read_text()
for anchor in ['traceRouteRaw','Cb6TrafficRequest.withTime','Cb6EtaCache.config(dir,seed,traffic)','MwmActivity.cb6Snapshot99']:
    if anchor not in engine:raise ValueError(anchor)
if 'time_unweighted' not in (p/'Cb6TrafficRequest.java').read_text() and 'time_unweighted' not in engine:raise ValueError('named ETA missing')
PY
printf "\ndependencies { implementation 'com.google.protobuf:protobuf-javalite:3.25.5' }\n" >> android/app/build.gradle
cp -R android/. "$product/android/"
touch "$product/.cb6-step100"
