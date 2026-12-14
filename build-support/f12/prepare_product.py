"""F12 source-only product preparation, no MWM/index/APK/test execution.
Reconstruct only the existing R3N routing-layer baseline and prepare a fail-closed
installer for the verified F11 source. The released/production branch is untouched.
"""
import difflib
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

BASE=Path("comaps")
PREV=Path("product-ref/build-support")
F11=Path("f11")
OUT=Path("f12-out")
ROUTING=Path("libs/routing")
FIXED="7113ccb5f086183f8884b2aa4e58c987466b6704"
F11_SHA="01a641e3ac54c38be6c0025aa5d3f2407fe81abb215f581741c6e01433d7c4a6"
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args): return subprocess.check_output(["git","-C",str(BASE),*args],text=True).strip()
def replace(p,old,new):
    text=p.read_text()
    assert text.count(old)==1,(str(p),old)
    p.write_text(text.replace(old,new,1))
def write_json(p,x):
    p.write_text(json.dumps(x,indent=2,ensure_ascii=False)+"\n")
OUT.mkdir(exist_ok=True)
assert git("rev-parse","HEAD")==FIXED
assert Path("f11.zip").stat().st_size==19311169
assert digest(Path("f11.zip"))==F11_SHA
assert "corrected fifth East paid ordinary endpoint" in (F11/"F11_FINAL_RESULT.txt").read_text()
# Exact original F11 source contents, only transfer integrity (no old test).
manifest=F11/"SOURCE_SHA256SUMS"
assert manifest.is_file()
for line in manifest.read_text().splitlines():
    sha,name=line.split(maxsplit=1)
    name=name.lstrip("*")
    p=F11/"overlay"/name
    assert p.is_file() and digest(p)==sha,name
    assert p.resolve().is_relative_to((F11/"overlay"/ROUTING).resolve()),name
# Reconstruct the *routing-only* R3N product stage, not whole app.
r2s=PREV/"r2s-actions"
for name,sha in json.loads((r2s/"manifest.json").read_text()).items():
    src=r2s/"overlay"/name
    assert digest(src)==sha,name
    assert Path(name).is_relative_to(ROUTING),name
    p=BASE/name
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(src.read_bytes())
r3l=PREV/"r3l"
subprocess.run(["git","-C",str(BASE),"apply","--include=libs/routing/*",str((r3l/"routing.patch").resolve())],check=True)
for name in ("cb6_c_tariff.hpp","cb6_c_assets.hpp"):
    shutil.copyfile(r3l/name, BASE/ROUTING/name)
replace(BASE/ROUTING/"cb6_c_tariff.hpp","  Fare Lookup(int64_t version,","  bool Matches(int64_t version) const { return !m_bytes.empty() && version == 260830; }\n  Fare Lookup(int64_t version,")
replace(BASE/ROUTING/"index_graph_loader.cpp",
    "    if (m_cb6C && cb6::Region(m_dataSource.GetMwmValue(id).GetCountryFileName()) >= 0)\n      options.Remove(RoutingOptions::Toll);",
    """    if (m_cb6C)
    {
      int const region = cb6::Region(m_dataSource.GetMwmValue(id).GetCountryFileName());
      auto const & handle = m_dataSource.GetHandle(id);
      if (region >= 0 && handle.IsAlive() && handle.GetInfo() &&
          cb6::Asset(region).Matches(handle.GetInfo()->GetVersion()))
        options.Remove(RoutingOptions::Toll);
    }""")
replace(BASE/ROUTING/"index_graph_loader.cpp","    if (m_cb6C && region >= 0)",
    "    if (m_cb6C && region >= 0 && cb6::Asset(region).Matches(handle.GetInfo()->GetVersion()))")
# No Android assets, no tests. Inventory and preserve exact F11 candidate sources.
overlay=F11/"overlay"/ROUTING
entries={}
for p in sorted(overlay.rglob("*")):
    if p.is_file(): entries[str(ROUTING/p.relative_to(overlay))]=p
for name in ("cb6_free_candidates.hpp","routing_options.hpp"):
    src=F11/"compile-support"/name
    assert src.is_file(),name
    dst=str(ROUTING/name)
    # Support headers consumed by actual F11 host/ARM builds. Product settings
    # implementation is deliberately not replaced.
    if dst not in entries: entries[dst]=src
print("F12 F11_FILE_LIST", json.dumps(sorted(entries)),flush=True)
required={"index_router.cpp","index_graph.cpp","index_graph.hpp","index_graph_loader.cpp",
          "index_graph_loader.hpp","single_vehicle_world_graph.cpp","cb6_f10_fare.hpp"}
missing=required-{Path(x).name for x in entries}
assert not missing,missing
# F11 did not override these fixed-upstream companions. They must travel
# together with F11, rather than mixing F11 .cpp files with obsolete R2S ABI.
# Save exact CoMaps bytes, not newly generated route logic.
reset_names=("index_router.hpp","fake_graph.hpp","index_graph_starter.cpp","index_graph_starter.hpp")
for name in reset_names:
    key=str(ROUTING/name)
    if key in entries:
        continue
    src=OUT/"fixed-companions"/name
    src.parent.mkdir(exist_ok=True)
    src.write_bytes(subprocess.check_output(["git","-C",str(BASE),"show","HEAD:"+key]))
    entries[key]=src
print("F12 FIXED_COMPANIONS",json.dumps(reset_names),flush=True)
# Do not replace warning and product persistent configuration classes silently.
preserve=("routing_options.cpp","route.hpp","routing_session.hpp")
for name in preserve:
    key=str(ROUTING/name)
    if key in entries:
        assert entries[key].read_bytes()==(BASE/key).read_bytes(),("product-owned conflict",key)
        del entries[key]
protected_before={str(ROUTING/name):digest(BASE/ROUTING/name) for name in preserve}
source=(entries[str(ROUTING/"index_router.cpp")]).read_text()
header=(entries[str(ROUTING/"index_router.hpp")]).read_text()
graph=(entries[str(ROUTING/"index_graph.cpp")]).read_text()
loader=(entries[str(ROUTING/"index_graph_loader.cpp")]).read_text()
for path,p in entries.items():
    for i,line in enumerate(p.read_text().splitlines(),1):
        if re.search(r"g_cb6RouteMode|CB6_F06Y_ISOLATED_ROUTE_TEST|m_cb6CActive|Cb6MapOptions|SetCb6OfficialFreeEnabled|SetCb6FareRegion",line):
            print("F12 SOURCE",path,i,line.strip(),flush=True)
assert "CB6 F11 rejected a certified paid endpoint or reconstructed segment" in source
assert "Cb6F10Paid(segment, m_router.m_dataSource)" in source
assert "cb6::F10Contains(cb6::kF10Paid, candidate, m_cb6FareRegion)" in graph
assert "bool cb6PaidJoint = false;" in graph
assert "if (eligible) graph->SetCb6FareRegion(region);" in loader
# Preserve R2S external interfaces if present in product. Fail closed otherwise.
api=("SetCb6StrictTollPolicy","SetCb6VersionedTollPolicy","SetCb6VersionedTollIndex",
     "SetCb6EdgeFilter","SetCb6RouteValidator")
api_missing=[name for name in api if name not in header or name not in source]
print("F12 RETIRED_LEGACY_API",json.dumps(api_missing),flush=True)
# Existing R3L warning API stays in Route / RoutingSession / JNI. F11 is
# independent of obsolete 260830 asset provider. Preserve warning on an actual
# covered-map version mismatch, never enable or consume the obsolete index.
product_router=OUT/"product-adaptations"/"index_router.cpp"
product_router.parent.mkdir(exist_ok=True)
product_router.write_text(source)
replace(product_router,"  vector<platform::CountryFile> speedCamProhibited;",'''  // F12: retain the R3N product warning interface without the old 260830 index.
  bool cb6UnknownFare = false;
  if (m_vehicleType == VehicleType::Car &&
      RoutingOptions::LoadOptionsFromSettings(m_vehicleType).Has(RoutingOptions::Option::Toll))
  {
    for (auto const & cb6RouteSegment : route.GetRouteSegments())
    {
      auto const & cb6Segment = cb6RouteSegment.GetSegment();
      if (!cb6Segment.IsRealSegment() || !m_numMwmIds->ContainsFileForMwm(cb6Segment.GetMwmId()))
        continue;
      auto const & cb6Region = m_numMwmIds->GetFile(cb6Segment.GetMwmId()).GetName();
      if (cb6Region != "Japan_Hokkaido Region_Sapporo" &&
          cb6Region != "Japan_Hokkaido Region_North" &&
          cb6Region != "Japan_Hokkaido Region_East" &&
          cb6Region != "Japan_Hokkaido Region_West")
        continue;
      auto const & cb6Handle = m_dataSource.GetHandle(cb6Segment.GetMwmId());
      if (!cb6Handle.IsAlive() || !cb6Handle.GetInfo() || cb6Handle.GetInfo()->GetVersion() != 261101)
        cb6UnknownFare = true;
    }
  }
  route.SetCb6UnknownFare(cb6UnknownFare);

  vector<platform::CountryFile> speedCamProhibited;''')
original_router_sha=digest(entries[str(ROUTING/"index_router.cpp")])
entries[str(ROUTING/"index_router.cpp")]=product_router
print("F12 PRODUCT_WARNING_ADAPTER",original_router_sha,digest(product_router),flush=True)

# A mode gate is not enabled in this preparation. Never compile harness macro or
# modify the actual production build entrypoint. Save evidence and exact source.
out_overlay=OUT/"candidate"/"overlay"
out_overlay.mkdir(parents=True,exist_ok=True)
records=[]
patch_lines=[]
for name,src in sorted(entries.items()):
    target=BASE/name
    old=target.read_bytes() if target.is_file() else None
    new=src.read_bytes()
    dest=out_overlay/name
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(new)
    records.append({"path":name,"old_sha256":hashlib.sha256(old).hexdigest() if old is not None else None,
                    "new_sha256":hashlib.sha256(new).hexdigest(),"bytes":len(new),
                    "from":str(src)})
    if old!=new:
        patch_lines.extend(difflib.unified_diff((old or b"").decode().splitlines(keepends=True),new.decode().splitlines(keepends=True),
                            fromfile="a/"+name if old is not None else "/dev/null",tofile="b/"+name))
(OUT/"F12_R3N_to_F11_source_candidate.diff").write_text("".join(patch_lines))
write_json(OUT/"candidate"/"manifest.json",{"comaps":FIXED,"F11_run":49282510741,
    "F11_artifact":16749049432,"F11_sha256":F11_SHA,"product_reference":"619e2ba9dec577a2f745a8af07f7039c5d745b7b",
    "mode_activation":False,"product_preserve":protected_before,"retired_legacy_api":api_missing,"files":records})
write_json(OUT/"F12_static_compatibility.json",{"retired_legacy_api":api_missing,"files":len(records),
    "previous_results_inherited":True,"mode_enabled":False,"actual_product_applied":False})
shutil.copyfile(F11/"F11_FINAL_RESULT.txt",OUT/"F11_FINAL_RESULT_INHERITED.txt")
assert set(api_missing)==set(api),("partially retained obsolete interfaces; reconcile before install",api_missing)
# Create the actual reusable integration script: require exact original product
# hashes for all files before any write. Only use on a disposable product tree.
shutil.copyfile("handoff/build-support/f12/apply_product.py",OUT/"candidate"/"apply_product.py")
subprocess.run([sys.executable,str(OUT/"candidate"/"apply_product.py"),str(BASE),"--apply","--routing-preparation"],check=True)
report={"fixed_comaps":FIXED,"product_reference":"619e2ba9dec577a2f745a8af07f7039c5d745b7b",
        "source_files":len(records),"f11_original_untouched":True,"product_router_warning_adapter":True,"product_owned_files_unchanged":True,
        "product_mode1_enabled":False,"apk_generated":False,"indexes_regenerated":False,"mwm_downloaded":False,
        "previous_pass_retested":False,"legacy_provider_retired_from_candidate":True,"external_calls_full_product_gate":"deferred until complete product tree application","scope":"routing-only source-preparation, not a complete application build or compilation"}
write_json(OUT/"F12_PREPARATION_RESULT.json",report)
print("F12 PREPARED",json.dumps(report),flush=True)
