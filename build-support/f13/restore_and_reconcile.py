"""Restore the actual F13 product source snapshot; merge only proved projection overload.
No previous product-stage rerun, no guessed baseline.
"""
import hashlib
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

root=Path(sys.argv[1]).resolve()
source=Path(sys.argv[2]).resolve()
f12=Path(sys.argv[3]).resolve()
dst=Path(sys.argv[4]).resolve()
out=Path(sys.argv[5]).resolve()
out.mkdir(parents=True,exist_ok=True)
def sha(b): return hashlib.sha256(b).hexdigest()
def file_sha(p): return sha(p.read_bytes()) if p.is_file() else None
def safe(rel):
    p=root/rel
    assert p.resolve().is_relative_to(root) and not p.is_symlink(),rel
    return p
with zipfile.ZipFile(source) as z:
    m=json.loads(z.read("F13_SOURCE_MANIFEST.json"))
    assert m["base"]=="7113ccb5f086183f8884b2aa4e58c987466b6704"
    assert len(m["files"])==95
    for item in m["files"]:
        p=safe(item["path"])
        if item.get("delete"):
            if p.exists(): p.unlink()
        else:
            data=z.read(item["path"])
            assert len(data)==item["bytes"] and sha(data)==item["sha256"],item["path"]
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(data)
    print("F13 ACTUAL BASELINE SOURCE RESTORED",len(m["files"]),flush=True)
shutil.copytree(f12,dst)
manifest=dst/"candidate/manifest.json"
data=json.loads(manifest.read_text())
byname={item["path"]:item for item in data["files"]}
mismatches=[{"path":name,"expected":item["old_sha256"],"actual":file_sha(safe(name))}
            for name,item in byname.items() if file_sha(safe(name))!=item["old_sha256"]]
(out/"F13_ACTUAL_BASELINE_DIFFERENCES.json").write_text(json.dumps(mismatches,indent=2)+"\n")
print("F13 ACTUAL BASELINE DIFFERENCES",json.dumps(mismatches),flush=True)
cpp="libs/routing/index_router.cpp"
hpp="libs/routing/index_router.hpp"
assert {x["path"] for x in mismatches}=={cpp,hpp},mismatches
# The additional road-projection overload was seen in the actual R3N log.
# Remove just that delta in memory and REQUIRE the exact F12 expected SHA.
pattern=re.compile(r"  return FindClosestProjectionToRoad\(m_roadGraph, point, direction, radius, proj\);\n\}\n\nbool IndexRouter::FindClosestProjectionToRoad\(IRoadGraph const & graph, m2::PointD const & point,\n[ \t]*m2::PointD const & direction, double radius, EdgeProj & proj\)\n\{\n")
actual=safe(cpp).read_text()
found=list(pattern.finditer(actual))
assert len(found)==1,"projection CPP overload"
projection=found[0].group(0)
norm=actual[:found[0].start()]+actual[found[0].end():]
assert norm.count("  graph.FindClosestEdges(rect, count, candidates);")==1
norm=norm.replace("  graph.FindClosestEdges(rect, count, candidates);","  m_roadGraph.FindClosestEdges(rect, count, candidates);",1)
assert sha(norm.encode())==byname[cpp]["old_sha256"],"projection delta is not the only CPP mismatch"
hactual=safe(hpp).read_text()
hp=re.compile(r"  static bool FindClosestProjectionToRoad\(IRoadGraph const & graph, m2::PointD const & point,\n[ \t]*m2::PointD const & direction, double radius, EdgeProj & proj\);\n")
hf=list(hp.finditer(hactual))
assert len(hf)==1,"projection header overload"
hprojection=hf[0].group(0)
hnorm=hactual[:hf[0].start()]+hactual[hf[0].end():]
assert sha(hnorm.encode())==byname[hpp]["old_sha256"],"projection delta is not the only header mismatch"
# Preserve the exact existing overload in the F11/F12 candidate without bringing
# back the obsolete fare-provider API.
cpath=dst/"candidate/overlay"/cpp
candidate=cpath.read_text()
a=candidate.index("bool IndexRouter::FindClosestProjectionToRoad(m2::PointD const & point,")
b=candidate.index("\n{\n",a)+3
segment=candidate[b:candidate.index("\n}\n",b)]
assert segment.count("  m_roadGraph.FindClosestEdges(rect, count, candidates);")==1
segment=segment.replace("  m_roadGraph.FindClosestEdges(rect, count, candidates);","  graph.FindClosestEdges(rect, count, candidates);",1)
candidate=candidate[:b]+projection+segment+candidate[candidate.index("\n}\n",b):]
cpath.write_text(candidate)
hpath=dst/"candidate/overlay"/hpp
candidate=hpath.read_text()
a=candidate.index("  bool FindClosestProjectionToRoad(m2::PointD const & point,")
b=candidate.index("EdgeProj & proj) override;\n",a)+len("EdgeProj & proj) override;\n")
hpath.write_text(candidate[:b]+hprojection+candidate[b:])
for name in (cpp,hpp):
    item=byname[name]
    item["F12_original_old_sha256"]=item["old_sha256"]
    item["F12_original_new_sha256"]=item["new_sha256"]
    item["old_sha256"]=file_sha(safe(name))
    item["new_sha256"]=file_sha(dst/"candidate/overlay"/name)
    item["bytes"]=(dst/"candidate/overlay"/name).stat().st_size
    item["from"]="F12 candidate + exact existing product road projection overload"
manifest.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n")
shutil.copyfile(manifest,out/"F13_RECONCILED_PRODUCT_MANIFEST.json")
print("F13 EXACT PRODUCT PROJECTION DELTA PRESERVED; both normalized original hashes match F12",flush=True)
