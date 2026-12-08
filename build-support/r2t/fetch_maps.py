import base64
import hashlib
import json
import re
import shutil
from pathlib import Path
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import urlopen

root = Path("comaps")
catalog = json.loads((root / "data/countries.txt").read_text())
version, series = catalog["v"], catalog["map_series"]
assert (version, series) == (260830, "2026.06.28")
mirror_json = re.search(r'#define DEFAULT_URLS_JSON R"\((.*?)\)"', (root / "private.h").read_text())[1]
mirrors = list(dict.fromkeys(["https://mapgen-fi-1.comaps.app/"] + json.loads(mirror_json)))
def leaves(node):
    yield node
    for child in node.get("g", []):
        yield from leaves(child)
items = {n["id"]: n for n in leaves(catalog)}
Path("maps").mkdir(exist_ok=True)
Path("evidence").mkdir(exist_ok=True)
receipt = {}
for region in ("East","North","West","Sapporo"):
    country = f"Japan_Hokkaido Region_{region}"
    item = items[country]
    name = country + ".mwm"
    target = Path("maps") / name
    results = []
    for mirror in mirrors:
        url = f"{mirror.rstrip('/')}/maps/{series}/{version}/{quote(name)}"
        try:
            with urlopen(url, timeout=35) as src, target.open("wb") as dst:
                shutil.copyfileobj(src, dst, 1 << 20)
            with target.open("rb") as f:
                sha = hashlib.file_digest(f, "sha1").digest()
            if target.stat().st_size != item["s"] or base64.b64encode(sha).decode() != item["sha1_base64"]:
                raise ValueError("content differs from pinned map catalog")
            receipt[country] = dict(url=url, size=item["s"], sha1=sha.hex(), version=version)
            break
        except (OSError, URLError, ValueError) as e:
            target.unlink(missing_ok=True)
            results.append([url, str(e)])
    if country not in receipt:
        receipt[country] = dict(errors=results)
    print(country, receipt[country], flush=True)
    Path("evidence/maps.json").write_text(json.dumps(receipt, indent=2))
if any("errors" in result for result in receipt.values()):
    raise SystemExit("Pinned maps unavailable or digest mismatch")
