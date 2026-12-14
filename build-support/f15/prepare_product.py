"""F15 direct reuse of signed previous product data and F14 source.
No MWM distributor access, index build, sprite generation, or old route tests.
"""
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

phase=sys.argv[1]
root=Path(sys.argv[2]).resolve()
prior=Path(sys.argv[3]).resolve()
out=Path(sys.argv[4]).resolve()
out.mkdir(parents=True,exist_ok=True)
fixed="7113ccb5f086183f8884b2aa4e58c987466b6704"
def sha(b): return hashlib.sha256(b).hexdigest()
def file_sha(p):
    with p.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
def safe(rel):
    p=root/rel
    assert p.resolve().is_relative_to(root),rel
    return p
results=list(prior.rglob("APK_RESULT.json"))
apks=list(prior.rglob("*.apk"))
assert len(results)==1 and len(apks)==1,(results,apks)
old_result=json.loads(results[0].read_text())
old_apk=apks[0]
assert old_result["build_exit"]==0
assert old_apk.stat().st_size==old_result["bytes"] and file_sha(old_apk)==old_result["sha256"]
assert old_result["certificate_sha256"]=="0cccc7c349bcc0005f53aa1a58f42b1c8ec6a387513f7c33576390842eac301a"
(out/"R3N_APK_RESULT_INHERITED.json").write_text(json.dumps(old_result,indent=2)+"\n")
if phase=="assets":
    # These were generated in the old successful product workflow. Restore
    # packaged exact bytes instead of generating symbols or reconstructing PNGs.
    jartic=safe("android/app/src/main/assets/jartic")
    if jartic.exists():
        assert jartic.is_dir() and not jartic.is_symlink()
        shutil.rmtree(jartic)
    jartic.mkdir(parents=True)
    rows=[]
    with zipfile.ZipFile(old_apk) as z:
        for item in z.infolist():
            n=item.filename
            if item.is_dir(): continue
            if n.startswith("assets/symbols/"):
                dest=safe("data/"+n.removeprefix("assets/"))
            elif n.startswith("assets/jartic/"):
                dest=safe("android/app/src/main/"+n)
            elif n in ("assets/World.mwm","assets/WorldCoasts.mwm"):
                dest=safe("data/"+n.removeprefix("assets/"))
                # A broken symlink may identify an existing packaged world data
                # path. Reuse only the saved APK bytes, never a map server.
                if dest.is_symlink(): dest=dest.resolve()
                assert dest.is_relative_to(root)
            else: continue
            b=z.read(item)
            dest.parent.mkdir(parents=True,exist_ok=True)
            if not dest.is_file() or dest.read_bytes()!=b:
                dest.write_bytes(b)
            rows.append({"apk_path":n,"source_path":str(dest.relative_to(root)),"sha256":sha(b),"bytes":len(b)})
    old_names={x["apk_path"] for x in rows}
    assert "assets/jartic/regulation.pmtiles" in old_names
    for name in ("sprite.png","sprite@2x.png","sprite.json","sprite@2x.json","native-style.json"):
        assert "assets/jartic/"+name in old_names,name
    assert "assets/jartic/index.html" not in old_names
    assert sum(n.startswith("assets/symbols/") and n.endswith(".sdf") for n in old_names)>=12
    (out/"F15_DIRECT_PACKAGED_ASSET_REUSE.json").write_text(json.dumps(rows,indent=2)+"\n")
    print("F15 saved APK asset bytes restored",len(rows),flush=True)
    print("F15 saved MWM entries restored from APK only",[n for n in old_names if n.endswith(".mwm")],flush=True)
elif phase=="source":
    f14=Path(sys.argv[5]).resolve()
    f13=Path(sys.argv[6]).resolve()
    act=json.loads((f14/"F14_ACTIVATION_RESULT.json").read_text())
    assert act["product_sdk_argument"]=="-DCB6_F13_PRODUCT_ROUTE_READY=ON" and act["final_snapshot_files"]==99
    assert "active ARM64 router compile PASS" in (f14/"F14_FINAL_RESULT.txt").read_text()
    assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==fixed
    with zipfile.ZipFile(f13/"F13_R3N_BASELINE_SOURCES.zip") as z:
        prior_manifest=json.loads(z.read("F13_SOURCE_MANIFEST.json"))
    assert prior_manifest["base"]==fixed and len(prior_manifest["files"])==95
    with zipfile.ZipFile(f14/"F14_PRODUCT_MODE1_SOURCE_CANDIDATE.zip") as z:
        m=json.loads(z.read("F14_SOURCE_MANIFEST.json"))
        assert m["base"]==fixed and len(m["files"])==99 and m["product_opt_in"]=="-DCB6_F13_PRODUCT_ROUTE_READY=ON"
        current={x["path"] for x in m["files"]}
        reset=[]
        # Full product had old R2S source edits that F13 intentionally reset
        # to CoMaps. Such upstream-identical files are absent from F14 delta:
        # restore them explicitly instead of retaining retired provider code.
        for row in prior_manifest["files"]:
            rel=row["path"]
            if rel in current: continue
            p=safe(rel)
            res=subprocess.run(["git","-C",str(root),"show","HEAD:"+rel],capture_output=True)
            if res.returncode==0:
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_bytes(res.stdout)
                reset.append({"path":rel,"action":"restore fixed source","sha256":sha(res.stdout)})
            elif p.exists():
                assert p.is_file() and not p.is_symlink()
                p.unlink()
                reset.append({"path":rel,"action":"remove retired untracked source"})
        for row in m["files"]:
            rel=row["path"]
            p=safe(rel)
            assert not p.is_symlink() and "/assets/" not in rel and not rel.endswith(".mwm"),rel
            if row.get("delete"):
                if p.exists(): p.unlink()
                continue
            b=z.read(rel)
            assert len(b)==row["bytes"] and sha(b)==row["sha256"],rel
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(b)
        for row in m["files"]:
            if not row.get("delete"): assert file_sha(safe(row["path"]))==row["sha256"],row["path"]
    assert "-DCB6_F13_PRODUCT_ROUTE_READY=ON" in safe("android/sdk/build.gradle").read_text()
    assert file_sha(safe("libs/routing/index_router.cpp"))==act["F13_router_sha256"]
    assert "g_cb6RouteMode{0}" in safe("libs/routing/routing_options.hpp").read_text()
    assert "CB6 F11 rejected a certified paid endpoint or reconstructed segment" in safe("libs/routing/index_router.cpp").read_text()
    (out/"F15_F14_SOURCE_APPLIED.json").write_text(json.dumps({"F14_artifact":16752542197,"source_files":99,"reset_to_fixed":reset,
        "sdk_opt_in":"ON","F14_router_sha256":act["F13_router_sha256"]},indent=2)+"\n")
    print("F15 exact F14 99 source files applied, fixed source resets",json.dumps(reset),flush=True)
else: raise ValueError(phase)
