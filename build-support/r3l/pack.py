"""Package the inherited direction index for Android. No map extraction."""
import gzip
import itertools
import json
from pathlib import Path
import struct
import sys

STATES = {"ordinary": 0, "paid": 1, "free": 2, "unknown": 3}
REGIONS = ("East", "North", "West", "Sapporo")


def pack(source, output):
    output.mkdir(parents=True, exist_ok=True)
    maps = json.loads((source / "maps.json").read_text())
    for region in REGIONS:
        country = "Japan_Hokkaido Region_" + region
        folder = source / country
        version = maps[country]["version"]
        if version != 260830:
            raise ValueError("Unexpected map version")
        tariffs = {}
        with gzip.open(folder / "tariff.tsv.gz", "rt") as rows:
            next(rows)
            for row in rows:
                f, s, d, way, orientation, status, rule = row.split()
                key = int(f), int(s), int(d)
                value = STATES[status] if rule != "-" else STATES["unknown"]
                if key in tariffs and tariffs[key] != value:
                    value = STATES["unknown"]
                tariffs[key] = value
        spans = bytearray()
        previous = -1
        with gzip.open(folder / "base_index.txt.gz", "rt") as rows:
            records = (tuple(map(int, line.split())) for line in rows)
            for feature, group in itertools.groupby(records, key=lambda row: row[0]):
                entries = []
                for f, s, d, controlled, toll in group:
                    state = tariffs.pop((f, s, d), 3 if controlled or toll else 0)
                    if toll and state == STATES["free"]:
                        state = STATES["unknown"]
                    entries.append(((f << 33) | (d << 32) | s, state))
                for key, state in sorted(entries):
                    if key <= previous:
                        raise ValueError("Direction keys out of order")
                    if key == previous + 1 and spans and spans[-1] == state:
                        struct.pack_into("<Q", spans, len(spans) - 9, key)
                    else:
                        spans.extend(struct.pack("<QQB", key, key, state))
                    previous = key
        if tariffs:
            raise ValueError("Tariff key outside base inventory")
        payload = b"CB6C" + struct.pack("<II", version, len(spans) // 17) + spans
        (output / (region + ".bin.gz")).write_bytes(gzip.compress(payload, mtime=0))
        print(country, len(spans) // 17, "spans")


if __name__ == "__main__":
    pack(Path(sys.argv[1]), Path(sys.argv[2]))
