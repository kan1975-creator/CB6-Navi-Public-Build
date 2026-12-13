import csv,json,sys,zipfile
from pathlib import Path
root=Path(sys.argv[1]); out=Path(sys.argv[2]); out.mkdir(exist_ok=True)
a=list(csv.DictReader(open(root/'f08k/audit.csv'))); c=list(csv.DictReader(open(root/'F07Q_census_audit.csv')))
with zipfile.ZipFile(root/'CB6_16179761558.zip') as z: versions=json.loads(z.read('maps.json'))
lookup={(int(r['feature']),int(r['segment']),int(r['forward'])):r['census'] for r in c}
assert len(a)==16 and len(lookup)==42
rows=[]
for i,r in enumerate(a):
 keys=[json.loads(r[k]) for k in ('incoming_key','outgoing_key')]; direct=[lookup.get(tuple(k[1:]),'') for k in keys]; witnesses=json.loads(r['indirect_witness_keys']); ids=sorted({lookup[tuple(k[1:])] for k in witnesses if k[0]==r['region'] and tuple(k[1:]) in lookup}); rows.append(dict(candidate=i,entry_key=':'.join(map(str,keys[0][1:])),exit_key=':'.join(map(str,keys[1][1:])),direct_census=';'.join(filter(None,direct)),indirect_census=';'.join(ids),old_tariff_version=versions[r['region']]['version'],target_version=261101,full_history='unproven',boundary_27_30='unresolved',authorization='none',reason='rejected_adjacency_3741:0:0' if i==14 else 'indirect_overlap_not_directed_tariff_proof'))
with open(out/'boundary_audit.csv','w') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
print(json.dumps({'rows':len(rows),'direct':sum(bool(r['direct_census']) for r in rows),'indirect':sum(bool(r['indirect_census']) for r in rows),'authorized':0}))
