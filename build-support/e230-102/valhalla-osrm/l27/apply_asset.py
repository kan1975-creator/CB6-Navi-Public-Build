"""Overlay accepted direct-root updates on the asset consumed by GraphSignalTopology."""
import csv
import struct
import sys
from collections import Counter
from pathlib import Path
asset,delta=map(Path,sys.argv[1:])
data=asset.read_bytes()
size,=struct.unpack_from('>i',data)
rows=dict(struct.iter_unpack('>qq',data[4:]))
if len(rows)!=size or 4+16*size!=len(data):
    raise ValueError('Invalid existing graph asset')
roots=Counter(rows.values())
seen=set()
with delta.open(newline='') as stream:
    for r in csv.DictReader(stream):
        member,anchor=int(r['member_id']),int(r['center_id'])
        if member in seen or rows.get(anchor)!=anchor or rows.get(member)!=member or roots[member]!=1:
            raise ValueError('Conflicting membership delta')
        seen.add(member)
        rows[member]=anchor
if any(rows[c]!=c for c in rows.values()):
    raise ValueError('Indirect root')
asset.write_bytes(data[:4]+b''.join(struct.pack('>qq',m,c) for m,c in sorted(rows.items())))
