"""Install R3L on the pinned CoMaps tree, merging earlier CB6 edits."""
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
root = Path(sys.argv[1]).resolve()
r2s = here.parent / "r2s-actions"
assets = Path(sys.argv[2]) if len(sys.argv) == 3 else here / "assets"
def git(*args):
    return subprocess.check_output(["git", "-C", root, *args])

if git("rev-parse", "HEAD").strip() != b"7113ccb5f086183f8884b2aa4e58c987466b6704":
    raise ValueError("Unexpected CoMaps revision")
for name, digest in json.loads((r2s / "manifest.json").read_text()).items():
    overlay = r2s / "overlay" / name
    target = root / name
    incoming = overlay.read_bytes()
    if hashlib.sha256(incoming).hexdigest() != digest:
        raise ValueError(name)
    if target.exists() and target.read_bytes() != incoming:
        original = git("show", "HEAD:" + name)
        if target.read_bytes() != original:
            with tempfile.NamedTemporaryFile() as base:
                base.write(original)
                base.flush()
                incoming = subprocess.check_output(["git", "merge-file", "-p", target, base.name, overlay])
    target.write_bytes(incoming)
git("apply", str(here / "routing.patch"))
for name in ("cb6_c_tariff.hpp", "cb6_c_assets.hpp"):
    shutil.copyfile(here / name, root / "libs/routing" / name)
for region in ("East", "North", "West", "Sapporo"):
    payload = gzip.decompress((assets / (region + ".bin.gz")).read_bytes())
    (root / "android/app/src/main/assets" / ("cb6_r3l_" + region + ".bin")).write_bytes(payload)
