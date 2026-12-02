#!/usr/bin/env python3
"""Apply E900 C++/JNI and E905 Java after their exact baselines; no network."""
import csv, gzip, hashlib, json, struct, subprocess, sys
from pathlib import Path
if len(sys.argv)!=2:raise SystemExit('usage: apply_e905.py COMAPS_ROOT')
root=Path(sys.argv[1]).resolve();here=Path(__file__).resolve().parent
manifest=json.loads((here/'manifest.json').read_text());updates=[]
for rel,entry in manifest.items():
 dst=root/rel;src=here/'candidate'/rel
 if not dst.is_file() or not src.is_file():raise SystemExit('STOP_MISSING '+rel)
 expected=entry.get('expected_post_e856_sha256',entry.get('expected_post_e230_sha256'))
 if hashlib.sha256(dst.read_bytes()).hexdigest()!=expected:raise SystemExit('STOP_BASE_SHA_MISMATCH '+rel)
 data=src.read_bytes()
 if hashlib.sha256(data).hexdigest()!=entry['replacement_sha256']:raise SystemExit('STOP_CANDIDATE_SHA_MISMATCH '+rel)
 updates.append((dst,data))
for dst,data in updates:
 dst.write_bytes(data)
 print('APPLIED',dst.relative_to(root))
print('E905_APPLY_PASS')

# Offline graph topology is prepared once at build time and bundled in the APK.
graph=here/'graph'
java_dir=root/'android/app/src/main/java/app/organicmaps/cb6/signals'
provider=java_dir/'SQLiteSignalProvider.java'
text=provider.read_text()
anchor='    return new SignalSnapshot(points,members,centers);'
if text.count(anchor)!=1:raise SystemExit('Graph topology provider anchor changed')
provider.write_text(text.replace(anchor,'    GraphSignalTopology.apply(context,lat,lon,points,members,centers);\n'+anchor))
(java_dir/'GraphSignalTopology.java').write_bytes((graph/'GraphSignalTopology.java').read_bytes())
assets=root/'android/app/src/main/assets'
assets.mkdir(parents=True,exist_ok=True)
# B55 final direct memberships replace B41+B53 (not additive).
final_file = here / 'b55/final_members.csv.gz'
if hashlib.sha256(final_file.read_bytes()).hexdigest() != '45f47912a7211b16315a2ac7fb1d729742aa45cb87a4aafa1a381fc8b2d54f1b':
    raise ValueError('B55 membership 45f47912a7211b16315a2ac7fb1d729742aa45cb87a4aafa1a381fc8b2d54f1b mismatch')
with gzip.open(final_file, 'rt', newline='') as f:
    membership = {}
    for row in csv.DictReader(f):
        member, center = int(row['member_id']), int(row['center_id'])
        if member in membership: raise ValueError('Duplicate B55 member')
        membership[member] = center
if len(membership) != 30219 or any(membership.get(j) != j for j in membership.values()):
    raise ValueError('Invalid B55 membership')
with (assets / 'cb6_signal_members.bin').open('wb') as output:
    output.write(struct.pack('>i', len(membership)))
    for member, center in sorted(membership.items()):
        if membership.get(center) != center:
            raise ValueError(f'Indirect road membership {member}')
        output.write(struct.pack('>qq', member, center))
subprocess.run(['git', 'apply', str(here / 'b53/sqlite_signals.patch')], cwd=root, check=True)
