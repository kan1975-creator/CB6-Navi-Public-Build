import csv,gzip,io,json,zipfile,sys
from pathlib import Path
from collections import defaultdict,deque,Counter
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
def read(z,n):return list(csv.DictReader(io.TextIOWrapper(gzip.GzipFile(fileobj=z.open(n))),delimiter='\t'))
with zipfile.ZipFile(root/'CB6_F08J.zip') as z: rows=list(csv.DictReader(z.read('audit.csv').decode().splitlines()))
with zipfile.ZipFile(root/'CB6_16376436843.zip') as z,zipfile.ZipFile(root/'CB6_16309474451.zip') as c:
 maps=json.loads(z.read('maps.json')); other=json.loads(c.read('maps.json')); graphs={}
 for region in {r['region'] for r in rows}:
  assert maps[region]['version']==other[region]['version']==261101
  g=defaultdict(set); complete=defaultdict(set); structural=defaultdict(set)
  for e in read(z,region+'/native_edges.tsv.gz'):
   a=tuple(int(e[k]) for k in ('feature','segment','forward'));b=tuple(int(e[k]) for k in ('neighbor_feature','neighbor_segment','neighbor_forward'))
   if e['outgoing']=='1':
    g[a].add(b)
    if e['history_complete']=='1':complete[a].add(b)
  for e in read(c,region+'/ramp_connections.tsv.gz'):
   a=tuple(int(e['from_'+k]) for k in ('feature','segment','forward'));b=tuple(int(e['to_'+k]) for k in ('feature','segment','forward'));structural[a].add(b)
  graphs[region]=(g,complete,structural)
 def trace(g,start,end,ramps):
  q=deque([(start,0,[start])]);seen={(start,0)}
  while q:
   a,i,p=q.popleft()
   for b in sorted(g.get(a,())):
    if b[0] in (3472,15497):continue
    if b==end and i==len(ramps):return p+[b]
    j=i
    if i<len(ramps) and b[0]==ramps[i]:j=i+1
    elif not (i and b[0]==ramps[i-1]):continue
    if (b,j) not in seen:seen.add((b,j));q.append((b,j,p+[b]))
  return []
 for r in rows:
  g,complete,structural=graphs[r['region']];a=tuple(json.loads(r['incoming_key'])[1:]);b=tuple(json.loads(r['outgoing_key'])[1:]);ramps=list(map(int,r['ramp_features'].split(',')))
  p=trace(g,a,b,ramps);q=trace(complete,a,b,ramps)
  r['native_path']=json.dumps(p);r['history_complete_path']=json.dumps(q);r['native_status']='path_found' if p else 'not_covered_or_not_connected';r['native_ramp_key_coverage']=sum(tuple([d['feature'],*k]) in g for d in json.loads(r['ramp_attribute_evidence']) for k in d['direction_keys']);r['formal_ic']='unresolved';r['authorization']='none';r['boundary_status']='official_directed_boundary_witness_missing'
with (out/'audit.csv').open('w') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
s={'rows':len(rows),'native_paths':sum(r['native_status']=='path_found' for r in rows),'history_complete_paths':sum(r['history_complete_path']!='[]' for r in rows),'coverage_rows':sum(r['native_ramp_key_coverage']>0 for r in rows),'formal_new':0};(out/'summary.json').write_text(json.dumps(s,indent=2));print(s)
