import gzip
import json
from pathlib import Path
import subprocess
import tempfile
from pack import pack, REGIONS

here = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    maps = {}
    for suffix in REGIONS:
        country = "Japan_Hokkaido Region_" + suffix
        maps[country] = {"version": 260830}
        folder = root / country
        folder.mkdir()
        with gzip.open(folder / "base_index.txt.gz", "wt") as f:
            f.write("7 0 0 1 0\n7 0 1 1 0\n7 1 1 1 0\n8 0 1 0 0\n")
        with gzip.open(folder / "tariff.tsv.gz", "wt") as f:
            f.write("feature segment forward way direction status rule\n"
                    "7 0 0 1 0 free 2\n7 0 1 1 1 paid 1\n"
                    "7 1 1 2 1 free 2\n7 1 1 2 1 paid 3\n")
    (root / "maps.json").write_text(json.dumps(maps))
    pack(root, root / "assets")
    binfile = root / "test.bin"
    binfile.write_bytes(gzip.decompress((root / "assets/East.bin.gz").read_bytes()))
    subprocess.run(["c++", "-std=c++20", "-Wall", "-Werror", here / "check.cpp", "-o", root / "check"], check=True)
    subprocess.run([root / "check", binfile], check=True)
