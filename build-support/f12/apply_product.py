"""Apply prepared F12 source to exact R3N routing baseline only.
No native build, modes, APK, indexes, or map operations.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

par=argparse.ArgumentParser()
par.add_argument("source_tree",type=Path)
par.add_argument("--apply",action="store_true",help="write prepared files after all checks pass")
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
