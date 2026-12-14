"""F13: apply the verified F12 product candidate and prepare product mode gate.
No MWM, index, APK, or previous route tests. The full product tree is disposable.
"""
import argparse
import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument("root",type=Path)
p.add_argument("f12",type=Path)
p.add_argument("out",type=Path)
p.add_argument("--snapshot-only",action="store_true")
args=p.parse_args()
root=args.root.resolve()
f12=args.f12.resolve()
out=args.out.resolve()
out.mkdir(parents=True,exist_ok=True)
fixed="7113ccb5f086183f8884b2aa4e58c987466b6704"
def git(*a): return subprocess.check_output(["git","-C",str(root),*a])
def sha(data): return hashlib.sha256(data).hexdigest()
assert git("rev-parse","HEAD").decode().strip()==fixed
def snapshot(name):
    # Save complete *changed source* overlay, not data/assets or generated indexes.
    changed=set(git("diff","--name-only","-z","HEAD").decode().split("\0"))
    changed.update(git("ls-files","--others","--exclude-standard","-z").decode().split("\0"))
    rows=[]
    extensions={".cpp",".hpp",".h",".cc",".cxx",".c",".inc",".java",".kt",".kts",".gradle",".cmake",".xml",".py",".sh",".pro",".aidl"}
    with zipfile.ZipFile(out/name,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for rel in sorted(changed):
            if not rel or not (rel.startswith(("libs/","android/","tools/")) or rel=="CMakeLists.txt"): continue
            if "/assets/" in rel or "/build/" in rel or "/.gradle/" in rel or "/.cxx/" in rel: continue
            path=root/rel
            if path.suffix not in extensions and path.name!="CMakeLists.txt": continue
            if path.is_symlink(): raise RuntimeError("unexpected source symlink: "+rel)
            if not path.exists():
                rows.append({"path":rel,"delete":True})
                continue
            data=path.read_bytes()
            z.writestr(rel,data)
            rows.append({"path":rel,"sha256":sha(data),"bytes":len(data)})
        z.writestr("F13_SOURCE_MANIFEST.json",json.dumps({"base":fixed,"files":rows},indent=2))
    print("F13 SOURCE SNAPSHOT",name,len(rows),flush=True)
if not (out/"F13_R3N_BASELINE_SOURCES.zip").is_file():
    snapshot("F13_R3N_BASELINE_SOURCES.zip")
else:
    print("F13 baseline snapshot inherited without regeneration",flush=True)
if args.snapshot_only: sys.exit(0)
assert (root/"android/app/src/main/java").is_dir()
assert (root/"libs/map").is_dir()
result=json.loads((f12/"F12_PREPARATION_RESULT.json").read_text())
assert result["source_files"]==15 and result["product_mode1_enabled"] is False
assert result["f11_original_untouched"] is True
# This is the actual full-product gate. The F12 script refuses any unexpected
# original hashes or references to retired legacy API. No sparse bypass here.
subprocess.run([sys.executable,str(f12/"candidate/apply_product.py"),str(root),"--apply"],check=True)
routing=root/"libs/routing"
router=routing/"index_router.cpp"
cmake=routing/"CMakeLists.txt"
original_router=router.read_bytes()
s=original_router.decode()
assert s.count("RouterResultCode IndexRouter::CalculateRoute(")==1
assert "CB6 F11 rejected a certified paid endpoint or reconstructed segment" in s
assert "route.SetCb6UnknownFare(cb6UnknownFare);" in s
assert "CB6_F13_PRODUCT_ROUTE_READY" not in s
support=(routing/"routing_options.hpp").read_text()
assert "g_cb6RouteMode{0}" in support
# Compile-time explicit opt-in, default OFF. The code below is type checked in
# either build. The old test switch is never used in Android production.
s="#include <mutex>\n"+s
a=s.index("RouterResultCode IndexRouter::CalculateRoute(")
b=s.index("\n{",a)+2
gate=r"""
#if defined(__ANDROID__) && defined(CB6_F06Y_ISOLATED_ROUTE_TEST)
#error "F13 isolated route test switch is forbidden in Android product"
#endif
#ifndef CB6_F06Y_ISOLATED_ROUTE_TEST
#ifdef CB6_F13_PRODUCT_ROUTE_READY
  constexpr bool cb6ProductModeReady = true;
#else
  constexpr bool cb6ProductModeReady = false;
#endif
  // While the global F11 mode is scoped, serialize product route calls when
  // the explicit opt-in is enabled. Default-off behavior is unchanged.
  static std::recursive_mutex cb6ProductModeMutex;
  std::unique_lock<std::recursive_mutex> cb6ModeLock(cb6ProductModeMutex, std::defer_lock);
  if (cb6ProductModeReady)
    cb6ModeLock.lock();
  int const cb6PreviousMode = g_cb6RouteMode.load();
  SCOPE_GUARD(cb6ProductModeRestore, [&] {
    if (cb6ProductModeReady)
      g_cb6RouteMode.store(cb6PreviousMode);
  });
  if (cb6ProductModeReady)
  {
    bool cb6Eligible = false;
    try
    {
      auto const cb6Options = RoutingOptions::LoadOptionsFromSettings(m_vehicleType);
      cb6Eligible = m_vehicleType == VehicleType::Car &&
          cb6Options.Has(RoutingOptions::Option::Toll) &&
          !cb6Options.Has(RoutingOptions::Option::Motorway) &&
          !checkpoints.GetPoints().empty();
      if (cb6Eligible)
      {
        cb6Eligible = std::all_of(checkpoints.GetPoints().begin(), checkpoints.GetPoints().end(),
            [this](m2::PointD const & point) {
          auto const name = m_countryFileFn(point);
          if (name != "Japan_Hokkaido Region_Sapporo" &&
              name != "Japan_Hokkaido Region_North" &&
              name != "Japan_Hokkaido Region_East" &&
              name != "Japan_Hokkaido Region_West")
            return false;
          platform::CountryFile const file(name);
          if (!m_numMwmIds->ContainsFile(file))
            return false;
          auto const id = m_dataSource.GetMwmId(m_numMwmIds->GetId(file));
          return id.IsAlive() && id.GetInfo() && id.GetInfo()->GetVersion() == 261101;
        });
      }
    }
    catch (...)
    {
      // Missing/being-replaced MWM or lookup failure must use native policy.
      cb6Eligible = false;
    }
    g_cb6RouteMode.store(cb6Eligible ? 1 : 0);
  }
#endif
"""
s=s[:b]+gate+s[b:]
router.write_text(s)
# Configure a clearly named Android-only option without changing default Gradle
# args or the currently shipped product setting.
cm=cmake.read_text()
assert cm.count("omim_add_library(${PROJECT_NAME} ${SRC})")==1
assert "CB6_F13_PRODUCT_ROUTE_READY" not in cm
cm=cm.replace("omim_add_library(${PROJECT_NAME} ${SRC})",'''omim_add_library(${PROJECT_NAME} ${SRC})

option(CB6_F13_PRODUCT_ROUTE_READY "Opt in to verified 261101 CB6 car routing mode" OFF)
if(CB6_F13_PRODUCT_ROUTE_READY)
  if(NOT ANDROID)
    message(FATAL_ERROR "CB6 F13 product route mode is Android-only")
  endif()
  target_compile_definitions(${PROJECT_NAME} PRIVATE CB6_F13_PRODUCT_ROUTE_READY=1)
endif()
''',1)
cmake.write_text(cm)
# Confirm integration of product settings and warning across C++/JNI/Java.
opts=(routing/"routing_options.cpp").read_text()
session=(routing/"routing_session.hpp").read_text()
route=(routing/"route.hpp").read_text()
jni=(root/"android/sdk/src/main/cpp/app/organicmaps/sdk/Framework.cpp").read_text()
activity=(root/"android/app/src/main/java/app/organicmaps/MwmActivity.java").read_text()
assert "mode |= Toll;" in opts and "mode &= ~static_cast<uint32_t>(Motorway);" in opts
assert "HasCb6UnknownFare" in route and "HasCb6UnknownFare" in session
assert "Java_app_organicmaps_MwmActivity_nativeCb6UnknownFare" in jni
assert "nativeCb6UnknownFare()" in activity and "この経路には料金が確認できない区間があります。" in activity
assert "g_cb6RouteMode{0}" in (routing/"routing_options.hpp").read_text()
assert "CB6_F13_PRODUCT_ROUTE_READY=1" in cmake.read_text()
assert 'option(CB6_F13_PRODUCT_ROUTE_READY "Opt in to verified 261101 CB6 car routing mode" OFF)' in cmake.read_text()
# F11 original source bytes for other compiled TUs are preserved by F12.
manifest=json.loads((f12/"candidate/manifest.json").read_text())
for entry in manifest["files"]:
    rel=entry["path"]
    if rel=="libs/routing/index_router.cpp": continue
    assert sha((root/rel).read_bytes())==entry["new_sha256"],rel
for rel,digest in manifest["product_preserve"].items():
    assert sha((root/rel).read_bytes())==digest,rel
patchdir=out/"F13_connection_sources"
patchdir.mkdir(exist_ok=True)
for name in ("index_router.cpp","CMakeLists.txt"):
    (patchdir/name).write_bytes((routing/name).read_bytes())
details={"fixed_comaps":fixed,"F12_run":49285729269,"F12_artifact":16749588686,
    "full_product_api_gate":"PASS","settings_connection":"PASS","warning_jni_java_connection":"PASS",
    "mode1_product_default":0,"opt_in_cmake":"CB6_F13_PRODUCT_ROUTE_READY=OFF",
    "activation_conditions":["explicit Android build opt-in","Car","avoid toll roads enabled","avoid motorways disabled","all checkpoints map to one of four Hokkaido regions","all checkpoint MWM version 261101 and alive"],
    "scope_restore":"RAII, including cancellation and error return","global_mode_serialized_when_opted_in":True,
    "F12_router_sha256":sha(original_router),"F13_router_sha256":sha(router.read_bytes()),
    "changed_translation_units_for_ARM64":["index_router.cpp","index_graph_starter.cpp"],
    "inherited_F11_objects":["index_graph.o","index_graph_loader.o","single_vehicle_world_graph.o"],
    "prior_route_tests_reexecuted":False,"mwm_retrieved":False,"index_regenerated":False,"apk_generated":False}
(out/"F13_CONNECTION_RESULT.json").write_text(json.dumps(details,indent=2)+"\n")
snapshot("F13_FULL_PRODUCT_SOURCE_CANDIDATE.zip")
print("F13 CONNECTION",json.dumps(details),flush=True)
