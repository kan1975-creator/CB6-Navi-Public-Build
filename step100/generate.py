from pathlib import Path
exec(compile(Path('../step99/prepare_comparison.py').read_text(),'prepare_comparison.py','exec'))
# Input is Step99's pinned builder namespace. Emit precomputed byte changes only.
import gzip
by={}
for eid,v in targets.items():
    t=tiles[eid&mask]
    by.setdefault(eid&mask,[]).append((t.start+48*(eid>>25)+16,75,v))
for eid,v,_,_,_ in rows:
    t=tiles[eid&mask];off=t.start+48*(eid>>25)+16
    by.setdefault(eid&mask,[]).append((off,t.b[off],v))
assert len(rows)==1020 and not skipped
table=[]
for tid,changes in sorted(by.items()):
    n=f'{tid>>3:06d}'
    name='tiles/0/'+n[:3]+'/'+n[3:]+'.gph'
    table.append(name+' '+base64.b64encode(b''.join(struct.pack('<IBB',*r) for r in sorted(changes))).decode())
raw=('\n'.join(table)+'\n').encode()
encoded=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
assert sha(raw)=="140a790523daea6060c24cae0f99c8d9fde26c5edf8741bb998127b2b2fee854"
code=Path('Overlay.template').read_text().replace('@DATA@',','.join('"'+encoded[i:i+12000]+'"' for i in range(0,len(encoded),12000))).replace('@SHA@',sha(raw))
Path('Cb6Hierarchy100.java').write_text(code)
print('TABLE100',sha(raw),len(by),sum(len(v) for v in by.values()))
