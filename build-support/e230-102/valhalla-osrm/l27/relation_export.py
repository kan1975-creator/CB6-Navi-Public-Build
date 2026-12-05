import sqlite3,json,sys,os,hashlib
from pathlib import Path
from xml.sax.saxutils import quoteattr
from collections import Counter
src,out=map(Path,sys.argv[1:]); tmp=out.with_suffix('.tmp'); counts=Counter(); types={0:'node',1:'way',2:'relation'}
with sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as c,tmp.open('w',encoding='utf8') as f:
 f.write('<?xml version="1.0" encoding="UTF-8"?>\n<osm version="0.6" generator="CB6">\n')
 for i,t,m in c.execute('select id,tags,members from relations order by id'):
  tags=json.loads(t); f.write(f'<relation id="{i}" version="1">')
  for kind,ref,role in json.loads(m): f.write(f'<member type="{types[kind]}" ref="{int(ref)}" role={quoteattr(role)}/>')
  for k,v in tags.items(): f.write(f'<tag k={quoteattr(k)} v={quoteattr(v)}/>')
  f.write('</relation>\n'); counts[tags.get('type','')]+=1
 f.write('</osm>\n')
if sum(counts.values())!=14709 or counts['restriction']!=1033: raise ValueError(counts)
os.replace(tmp,out)
with out.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
Path(str(out)+'.sha256').write_text(f'{digest}  {out.name}\n'); print(json.dumps({'relations':sum(counts.values()),'types':dict(counts),'sha256':digest,'bytes':out.stat().st_size}))
