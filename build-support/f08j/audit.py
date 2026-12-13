import csv,gzip,json,zipfile,sys
from pathlib import Path
from collections import defaultdict,Counter
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
with zipfile.ZipFile(root/'CB6_F08I.zip') as z: rows=list(csv.DictReader(z.read('audit.csv').decode().splitlines()))
want=defaultdict(set)
for r in rows: want[r['region']].update(map(int,r['ramp_features'].split(',')))
roads=defaultdict(list);keys=defaultdict(set)
with zipfile.ZipFile(root/'CB6_16309474451.zip') as z:
 maps=json.loads(z.read('maps.json'))
 for region,ids in want.items():
  assert maps[region]['version']==261101
  for name,target in [('roads',roads),('keys',keys)]:
   with z.open(f'{region}/{name}.txt.gz') as f,gzip.GzipFile(fileobj=f) as g:
    for line in g:
     a=tuple(map(int,line.split()));k=(region,a[0])
     if a[0] in ids:
      if name=='roads':target[k].append(a[1:])
      else:target[k].add(a[1:])
for r in rows:
 ids=list(map(int,r['ramp_features'].split(',')));region=r['region']; data=[]
 for f in ids:
  rr=roads[region,f];kk=keys[region,f];assert rr and kk
  assert all(len(x)==7 for x in rr) and all(len(x)==2 for x in kk)
  assert all(s in {x[0] for x in rr} for s,d in kk)
  data.append({'feature':f,'raw_road_attributes':sorted({x[1:4]+x[6:] for x in rr}),'direction_keys':sorted(kk)})
 r['ramp_attribute_evidence']=json.dumps(data,separators=(',',':'));r['protected_ramp']=int(any(f in (3472,15497) for f in ids));r['formal_ic']='unresolved';r['authorization']='none';r['boundary_status']='no_official_directed_ramp_boundary_witness'
with (out/'audit.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
summary={'rows':len(rows),'features':len(roads),'direction_keys':sum(map(len,keys.values())),'protected_rows':sum(r['protected_ramp'] for r in rows),'formal_new':0,'raw_attributes_not_tariff':True};(out/'summary.json').write_text(json.dumps(summary,indent=2));print(summary)
