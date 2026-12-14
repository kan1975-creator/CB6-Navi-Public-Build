"""F14: directly restore the successful F13 product source snapshot and explicitly
enable the F13 Android routing opt-in in SDK Gradle. No APK/maps/index/old tests.
"""
import difflib
import hashlib
import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

root=Path(sys.argv[1]).resolve()
f13=Path(sys.argv[2]).resolve()
out=Path(sys.argv[3]).resolve()
out.mkdir(parents=True,exist_ok=True)
fixed="7113ccb5f086183f8884b2aa4e58c987466b6704"
def sha(data): return hashlib.sha256(data).hexdigest()
def safe(rel):
    p=root/rel
    assert p.resolve().is_relative_to(root) and not p.is_symlink(),rel
    assert not ("/assets/" in rel or rel.endswith(".mwm")),rel
    return p
assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==fixed
connection=json.loads((f13/"F13_CONNECTION_RESULT.json").read_text())
assert connection["full_product_api_gate"]=="PASS"
assert connection["settings_connection"]=="PASS"
assert connection["warning_jni_java_connection"]=="PASS"
assert connection["mode1_product_default"]==0
assert connection["opt_in_cmake"]=="CB6_F13_PRODUCT_ROUTE_READY=OFF"
assert "newly integrated ARM64 units PASS" in (f13/"F13_FINAL_RESULT.txt").read_text()
source=f13/"F13_FULL_PRODUCT_SOURCE_CANDIDATE.zip"
with zipfile.ZipFile(source) as z:
    manifest=json.loads(z.read("F13_SOURCE_MANIFEST.json"))
    assert manifest["base"]==fixed
    assert len(manifest["files"])==98
    for item in manifest["files"]:
        p=safe(item["path"])
        if item.get("delete"):
            if p.exists(): p.unlink()
        else:
            b=z.read(item["path"])
            assert len(b)==item["bytes"] and sha(b)==item["sha256"],item["path"]
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(b)
print("F14 F13 SOURCE RESTORED",len(manifest["files"]),flush=True)
routing=root/"libs/routing"
router=routing/"index_router.cpp"
router_source=router.read_bytes()
assert sha(router_source)==connection["F13_router_sha256"]
s=router_source.decode()
# Verify the existing F13 product activation code is the exact inherited code.
# This is a new build-connection check, not a prior route/graph test.
required=[
    "#ifdef CB6_F13_PRODUCT_ROUTE_READY",
    "constexpr bool cb6ProductModeReady = true;",
    "constexpr bool cb6ProductModeReady = false;",
    "m_vehicleType == VehicleType::Car",
    "cb6Options.Has(RoutingOptions::Option::Toll)",
    "!cb6Options.Has(RoutingOptions::Option::Motorway)",
    "!checkpoints.GetPoints().empty()",
    'name != "Japan_Hokkaido Region_Sapporo"',
    'name != "Japan_Hokkaido Region_North"',
    'name != "Japan_Hokkaido Region_East"',
    'name != "Japan_Hokkaido Region_West"',
    "m_numMwmIds->ContainsFile(file)",
    "id.IsAlive() && id.GetInfo() && id.GetInfo()->GetVersion() == 261101",
    "SCOPE_GUARD(cb6ProductModeRestore",
    "g_cb6RouteMode.store(cb6PreviousMode);",
    "g_cb6RouteMode.store(cb6Eligible ? 1 : 0);",
    "CB6 F11 rejected a certified paid endpoint or reconstructed segment",
    "route.SetCb6UnknownFare(cb6UnknownFare);",
    "FindClosestProjectionToRoad(IRoadGraph const & graph",
]
for item in required:
    assert item in s,item
cmake=(routing/"CMakeLists.txt").read_text()
assert 'option(CB6_F13_PRODUCT_ROUTE_READY "Opt in to verified 261101 CB6 car routing mode" OFF)' in cmake
assert "if(CB6_F13_PRODUCT_ROUTE_READY)" in cmake
assert "if(NOT ANDROID)" in cmake
assert "target_compile_definitions(${PROJECT_NAME} PRIVATE CB6_F13_PRODUCT_ROUTE_READY=1)" in cmake
assert "g_cb6RouteMode{0}" in (routing/"routing_options.hpp").read_text()
# Explicit product opt-in, with generic/host CMake default unchanged. This is the
# only F14 product source edit; F13 mode gating and F11 tariff sources stay exact.
rel="android/sdk/build.gradle"
gradle=root/rel
old=gradle.read_text()
anchor="        targets 'organicmaps'"
assert old.count(anchor)==1,"unexpected SDK CMake block"
assert "CB6_F13_PRODUCT_ROUTE_READY" not in old
new=old.replace(anchor,"        arguments += ['-DCB6_F13_PRODUCT_ROUTE_READY=ON']\n"+anchor,1)
gradle.write_text(new)
assert new.count("-DCB6_F13_PRODUCT_ROUTE_READY=ON")==1
assert new.replace("        arguments += ['-DCB6_F13_PRODUCT_ROUTE_READY=ON']\n","",1)==old
assert sha(router.read_bytes())==connection["F13_router_sha256"]
(out/"F14_ANDROID_PRODUCT_OPT_IN.diff").write_text("".join(difflib.unified_diff(
    old.splitlines(keepends=True),new.splitlines(keepends=True),fromfile="a/"+rel,tofile="b/"+rel)))
(out/"F14_android_sdk_build.gradle").write_text(new)
records={item["path"]:dict(item) for item in manifest["files"]}
records[rel]={"path":rel,"sha256":sha(gradle.read_bytes()),"bytes":gradle.stat().st_size}
# The final source package contains every inherited changed product source and
# the single Gradle edit, not old assets or new map/index data.
with zipfile.ZipFile(out/"F14_PRODUCT_MODE1_SOURCE_CANDIDATE.zip","w",compression=zipfile.ZIP_DEFLATED) as z:
    for name,item in sorted(records.items()):
        if item.get("delete"): continue
        data=safe(name).read_bytes()
        assert sha(data)==item["sha256"] and len(data)==item["bytes"],name
        z.writestr(name,data)
    z.writestr("F14_SOURCE_MANIFEST.json",json.dumps({"base":fixed,
        "F13_run":49288127298,"F13_artifact":16752120885,
        "files":list(records.values()),"product_opt_in":"-DCB6_F13_PRODUCT_ROUTE_READY=ON",
        "generic_cmake_default":"OFF","mode_initial_value":0},indent=2))
details={"fixed_comaps":fixed,"F13_run":49288127298,"F13_artifact":16752120885,
    "F13_snapshot_files":98,"final_snapshot_files":len(records),
    "actual_product_source_change":[rel],"product_sdk_argument":"-DCB6_F13_PRODUCT_ROUTE_READY=ON",
    "generic_cmake_default":"OFF","route_mode_initial_value":0,
    "conditions":connection["activation_conditions"],"scope_restore":connection["scope_restore"],
    "activation_source_integrity":"PASS","F13_router_sha256":connection["F13_router_sha256"],
    "SDK_gradle_before_sha256":sha(old.encode()),"SDK_gradle_after_sha256":sha(new.encode()),
    "prior_route_tests_reexecuted":False,"mwm_retrieved":False,"index_regenerated":False,"apk_generated":False}
(out/"F14_ACTIVATION_RESULT.json").write_text(json.dumps(details,indent=2)+"\n")
print("F14 PRODUCT CONNECTION",json.dumps(details),flush=True)
