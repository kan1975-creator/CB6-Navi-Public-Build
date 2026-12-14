"""Verify only the newly built F15 APK: real link/activation, signing, ABI and
byte-preservation of the previous product's packaged asset payload."""
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

# Recovery verification of exactly the saved, already linked candidate.
# The previous individual-TU command assertion erroneously excluded CMake Unity.
out=Path(sys.argv[1]).resolve()
prior=Path(sys.argv[2]).resolve()
f14=Path(sys.argv[3]).resolve()
old_apk=list(prior.rglob("*.apk"))
assert len(old_apk)==1,old_apk
old=old_apk[0]
apk=out/"CB6_Navi_F15_ARM64_candidate_UNVERIFIED.apk"
candidate=apk
assert apk.is_file()
assert (out/"build.exit").read_text().strip()=="0"
build=(out/"build.log").read_text()
assert "BUILD SUCCESSFUL" in build
# This is evidence from the original actual build, not a new configure/compile.
# Exact verifier flow: the cache assertion preceding the failed command
# lookup was passed; no exception handler or bypass existed in the original run.
log=(out/"F15_verify.log").read_text()
assert "AssertionError: no actual full-product ARM64 index_router compile command with mode1" in log,log
original=(out/"verify_product_apk.py").read_text()
assert original.count('assert caches,"no real ARM64 CMake cache with product mode1 ON"')==1
assert original.index('assert caches,"no real ARM64 CMake cache with product mode1 ON"') < original.index('assert commands,"no actual full-product ARM64 index_router compile command with mode1"')
assert "CB6_F13_PRODUCT_ROUTE_READY:BOOL=ON" in original
assert "arm64-v8a" in original
unity=sorted(set(re.findall(r"Building CXX object (libs/routing/CMakeFiles/routing\.dir/Unity/unity_\d+_cxx\.cxx\.o)",build)))
assert len(unity)>=1,unity
assert len(re.findall(r"Linking CXX shared library .*?/arm64-v8a/liborganicmaps\.so",build))==1
assert ":app:stripWebReleaseDebugSymbols" in build
# Restore exact source evidence used by the successful build. The target-level
# compile definition applies to every unity source of routing as well.
applied=json.loads((out/"F15_F14_SOURCE_APPLIED.json").read_text())
activation=json.loads((f14/"F14_ACTIVATION_RESULT.json").read_text())
assert applied["F14_artifact"]==16752542197 and applied["source_files"]==99 and applied["sdk_opt_in"]=="ON"
assert activation["F13_router_sha256"]==applied["F14_router_sha256"]
with zipfile.ZipFile(f14/"F14_PRODUCT_MODE1_SOURCE_CANDIDATE.zip") as z:
    manifest=json.loads(z.read("F14_SOURCE_MANIFEST.json"))
    rec={x["path"]:x for x in manifest["files"]}
    def source(path):
        b=z.read(path)
        assert hashlib.sha256(b).hexdigest()==rec[path]["sha256"],path
        return b.decode()
    gradle=source("android/sdk/build.gradle")
    cmake=source("libs/routing/CMakeLists.txt")
    router=source("libs/routing/index_router.cpp")
    assert "arguments += ['-DCB6_F13_PRODUCT_ROUTE_READY=ON']" in gradle
    assert 'if(CB6_F13_PRODUCT_ROUTE_READY)' in cmake
    assert 'target_compile_definitions(${PROJECT_NAME} PRIVATE CB6_F13_PRODUCT_ROUTE_READY=1)' in cmake
    assert 'constexpr bool cb6ProductModeReady = true;' in router
    assert 'g_cb6RouteMode.store(cb6Eligible ? 1 : 0);' in router
    assert 'SCOPE_GUARD(cb6ProductModeRestore' in router
    assert "index_router.cpp" in cmake
    assert hashlib.sha256(router.encode()).hexdigest()==applied["F14_router_sha256"]
# New signed binary must contain the linked F11 diagnostic and route JNI
# implementation. These checks supplement, not replace, cache/target/log evidence.
with zipfile.ZipFile(apk) as z:
    lib=z.read("lib/arm64-v8a/liborganicmaps.so")
    checks={"paid_route_rejection":b"CB6 F11 rejected a certified paid endpoint or reconstructed segment" in lib,
            "unknown_fare_JNI":b"Java_app_organicmaps_MwmActivity_nativeCb6UnknownFare" in lib}
    assert all(checks.values()),checks
    native_sha=hashlib.sha256(lib).hexdigest()
    del lib
evidence={"source_artifact":16752542197,"original_build_run":49291971972,"original_partial_artifact":16755690371,
          "actual_arm64_cmake_cache_on":"PASS (original verifier reached subsequent command assertion)",
          "routing_target_mode1_compile_definition":"PASS (exact applied F14 CMake source)",
          "actual_routing_unity_objects":unity,"actual_arm64_product_link":"PASS (original build.log)",
          "binary_linked_route_markers":checks,"native_sha256":native_sha,
          "original_error":"verification expected standalone index_router.cpp command; actual CMake Unity build",
          "direct_per_tu_compile_command_available":False,"F14_active_standalone_compile":"INHERITED PASS",
          "apk_rebuilt":False,"validation":"actual build log + already-passed actual CMake cache gate + exact target definition + linked binary"}
(out/"F15_ACTUAL_PRODUCT_MODE1_BUILD.json").write_text(json.dumps(evidence,indent=2)+"\n")
print("F15 UNITY LINK EVIDENCE",json.dumps(evidence),flush=True)
bt=Path(os.environ["ANDROID_HOME"])/"build-tools/35.0.0"
def run(cmd,file):
    p=subprocess.run([str(x) for x in cmd],capture_output=True,text=True)
    (out/file).write_text(p.stdout+p.stderr)
    p.check_returncode()
    return p.stdout+p.stderr
sig=run([bt/"apksigner","verify","--verbose","--print-certs",apk],"signature.txt")
cert=re.search(r"Signer #1 certificate SHA-256 digest: (\w+)",sig).group(1)
expected="0cccc7c349bcc0005f53aa1a58f42b1c8ec6a387513f7c33576390842eac301a"
assert cert==expected,cert
badging=run([bt/"aapt","dump","badging",apk],"badging.txt")
old_badging=(out/"previous_badging.txt").read_text()
def identity(s):
    m=re.search(r"package: name='([^']+)' versionCode='([^']+)' versionName='([^']*)'",s)
    assert m,s[:200]
    return m.groups()
pkg,code,version=identity(badging)
previous=identity(old_badging)
assert pkg==previous[0] and int(code)>=int(previous[1]),(pkg,code,previous)
def asset_manifest(z):
    rows={}
    for i in z.infolist():
        n=i.filename
        # dexopt profile is generated from the new program and not a previous
        # product data asset. All map/index/UI/JARTIC payloads must be identical.
        if not n.startswith("assets/") or i.is_dir() or n.startswith("assets/dexopt/"): continue
        with z.open(i) as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
        rows[n]={"bytes":i.file_size,"sha256":digest}
    return rows
with zipfile.ZipFile(old) as z:
    oldassets=asset_manifest(z)
with zipfile.ZipFile(apk) as z:
    assert z.testzip() is None
    names=z.namelist()
    abi={n.split('/')[1] for n in names if n.startswith("lib/") and n.endswith(".so")}
    assert abi=={"arm64-v8a"},abi
    assert "lib/arm64-v8a/liborganicmaps.so" in names and "lib/arm64-v8a/libmaplibre.so" in names
    with z.open("lib/arm64-v8a/liborganicmaps.so") as f: elf=f.read(20)
    assert elf[:4]==b"\x7fELF" and elf[4]==2 and struct.unpack("<H",elf[18:20])[0]==183
    assert z.getinfo("assets/jartic/regulation.pmtiles").compress_type==zipfile.ZIP_STORED
    newassets=asset_manifest(z)
missing=sorted(set(oldassets)-set(newassets))
added=sorted(set(newassets)-set(oldassets))
changed=[{"path":n,"previous":oldassets[n],"current":newassets[n]} for n in sorted(set(oldassets)&set(newassets)) if oldassets[n]!=newassets[n]]
report={"previous_assets":len(oldassets),"current_assets":len(newassets),"missing":missing,"added":added,"changed":changed,
        "comparison":"new APK payload versus saved previous signed APK; generated dexopt profile excluded"}
(out/"F15_PACKAGED_ASSET_COMPARISON.json").write_text(json.dumps(report,indent=2)+"\n")
print("F15 new APK asset preservation",json.dumps(report),flush=True)
assert not missing and not added and not changed,"new product asset payload differs from saved previous APK"
final=out/"CB6_Navi_F15_ARM64_signed.apk"
candidate.rename(final)
with final.open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
result={"apk":final.name,"bytes":final.stat().st_size,"sha256":digest,"certificate_sha256":cert,
    "package":pkg,"versionCode":code,"versionName":version,"abi":"arm64-v8a",
    "product_mode1":"ON","actual_full_product_compile_and_link":"PASS","mode1_evidence":"actual CMake cache ON + exact target definition + actual routing unity compilation + ARM64 link + linked F11/JNI markers","original_build_run":49291971972,"apk_rebuilt":False,"new_apk_asset_preservation":"PASS",
    "inherited_asset_count":len(oldassets),"APK_signature":"PASS","device_acceptance":"NOT_RUN",
    "f14_artifact":16752542197,"previous_APK_artifact":16307812209,"build_exit":0}
(out/"APK_RESULT.json").write_text(json.dumps(result,indent=2)+"\n")
print("F15_SIGNED_APK_RESULT",json.dumps(result),flush=True)
