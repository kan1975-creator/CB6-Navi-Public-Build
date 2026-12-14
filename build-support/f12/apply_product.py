"""Apply prepared F12 source to exact R3N routing baseline only.
No native build, modes, APK, indexes, or map operations.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import re
import os

par=argparse.ArgumentParser()
par.add_argument("source_tree",type=Path)
par.add_argument("--apply",action="store_true",help="write prepared files after all checks pass")
par.add_argument("--routing-preparation",action="store_true",help="allow only a sparse routing-only rehearsal, never full product")
args=par.parse_args()
root=args.source_tree.resolve()
package=Path(__file__).resolve().parent
data=json.loads((package/"manifest.json").read_text())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
def safe(relative):
    p=root/relative
    assert not p.is_symlink()
    assert p.resolve().is_relative_to(root/"libs/routing"),relative
    return p
assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==data["comaps"]
assert data["mode_activation"] is False
for relative,digest in data["product_preserve"].items():
    assert sha(safe(relative))==digest,("protected product file changed",relative)
pending=[]
for item in data["files"]:
    relative=item["path"]
    p=safe(relative)
    src=package/"overlay"/relative
    assert sha(src)==item["new_sha256"],("candidate source integrity",relative)
    assert sha(p)==item["old_sha256"],("product baseline differs",relative)
    pending.append((p,src,item))
# Retired 260830/R2S provider symbols cannot be left as dangling callers.
# In preparation mode only the actual routing subtree is present; real product
# application must also check all product C++/Java/Kotlin source.
obsolete=set(data.get("retired_legacy_api",[])) | {
    "Cb6MapOptions","ValidateCb6C","m_cb6CActive","Cb6EdgeFilter","IsCb6PureConnector","AreCb6ConnectorsAdjacent"
}
pattern=re.compile(r"\b(?:"+"|".join(re.escape(x) for x in sorted(obsolete))+r")\b")
pending_paths={p.resolve():src for p,src,item in pending}
def scan(p,src):
    if p.suffix not in {".cpp",".hpp",".h",".cc",".cxx",".inc",".java",".kt",".kts"}: return
    text=src.read_text(errors="replace")
    matches=sorted(set(pattern.findall(text)))
    assert not matches,("obsolete route API still referenced",str(p.relative_to(root)),matches)
for p,src,item in pending:
    scan(p,src)
for p in (root/"libs/routing").rglob("*"):
    if p.is_file() and p.resolve() not in pending_paths: scan(p,p)
if args.routing_preparation:
    assert not (root/"android").exists(), "preparation bypass forbidden in a full product tree"
    print("F12 routing subtree obsolete-caller gate PASS; full product gate deferred")
else:
    assert (root/"android/app/src/main/java").is_dir() and (root/"libs/map").is_dir(), "complete product tree required"
    for folder in (root/"libs", root/"android"):
        for current,dirs,files in os.walk(folder):
            dirs[:]=[d for d in dirs if d not in {".git",".gradle","build",".cxx","node_modules"}]
            for name in files:
                p=Path(current)/name
                if p.is_relative_to(root/"libs/routing"): continue
                scan(p,p)
    print("F12 full product obsolete-caller gate PASS")
if not args.apply:
    print("F12 exact baseline preflight PASS",len(pending))
else:
    for p,src,item in pending:
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(src.read_bytes())
    for p,src,item in pending:
        assert sha(p)==item["new_sha256"],("candidate application integrity",item["path"])
    for relative,digest in data["product_preserve"].items():
        assert sha(safe(relative))==digest,("protected product file changed",relative)
    print("F12 source-only application PASS",len(pending))
