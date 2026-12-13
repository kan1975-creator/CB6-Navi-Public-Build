import csv,json,ast,sys,zipfile
from pathlib import Path
from collections import defaultdict,Counter
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
def read(name,sep=','):
 with (root/name).open() as f:return list(csv.DictReader(f,delimiter=sep))
with zipfile.ZipFile(root/'CB6_F08G.zip') as z: candidates=list(csv.DictReader(z.read('candidates.csv').decode().splitlines()))
region='Japan_Hokkaido Region_Sapporo'
def key(r):return (region,int(r['feature']),int(r['segment']),int(r['forward']))
evidence={key(r):r for r in read('F07Q_census_audit.csv')}
assert len(evidence)==42
# Join existing structural witnesses to candidate directed endpoints; never infer tariff from reachability.
paths=defaultdict(list)
for name,col in [('F07E_opposite_trace.tsv','path'),('F07E_remaining5_unfiltered.tsv','structural_path')]:
 for r in read(name,'\t'):
  if r[col]:
   try: p=ast.literal_eval(r[col])
   except (ValueError,SyntaxError):continue
   if isinstance(p,list):paths[key(r)].append((name,[ (region,*x) for x in p if isinstance(x,(tuple,list)) and len(x)==3]))
for r in read('F07E_directional_trace.tsv','\t'):
 if r['directed_topology_reachable']=='True':paths[key(r)].append(('F07E_directional_trace.tsv',[(region,*ast.literal_eval(r['ramp_from'])),(region,*ast.literal_eval(r['ramp_to']))]))
idx=defaultdict(set)
for k,ps in paths.items():
 if k in evidence:
  for name,p in ps:
   for x in p:idx[x].add(k)
counts=Counter()
for r in candidates:
 hits=set()
 for col in ('incoming_key','outgoing_key'):
  x=json.loads(r[col]);
  if x and x[1] not in (3472,15497):hits.update(idx[tuple(x)])
 r['indirect_witness_keys']=json.dumps(sorted(hits));r['indirect_census_ids']=';'.join(sorted({evidence[k]['census'] for k in hits}));r['indirect_status']='structural_overlap' if hits else 'unresolved';counts[r['indirect_status']]+=1
 assert r['authorization']=='none' and r['formal_ic']=='unresolved'
with (out/'candidates.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(candidates[0]));w.writeheader();w.writerows(candidates)
summary={'rows':len(candidates),'counts':dict(counts),'witness_keys':len(set(paths)&set(evidence)),'formal_new':0,'method':'directed endpoint overlap with existing structural witnesses, not full route proof'}
(out/'summary.json').write_text(json.dumps(summary,indent=2));print(summary)
