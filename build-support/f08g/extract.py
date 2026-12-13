import csv,gzip,io,json,zipfile,sys
from pathlib import Path
from collections import Counter
root=Path(sys.argv[1]); out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
with zipfile.ZipFile(root/'CB6_16309474451.zip') as z, zipfile.ZipFile(root/'CB6_16179761558.zip') as old:
 maps=json.loads(z.read('maps.json')); prior=json.loads(old.read('maps.json'))
 assert all(x['version']==261101 for x in maps.values())
 assert all(x['version']==260830 for x in prior.values())
 with open(root/'F07Q_census_audit.csv') as f: evidence={('Japan_Hokkaido Region_Sapporo',int(r['feature']),int(r['segment']),int(r['forward'])):r['census'] for r in csv.DictReader(f)}
 assert len(evidence)==42
 def rows(n):
  with z.open(n) as f, gzip.GzipFile(fileobj=f) as g,io.TextIOWrapper(g) as t: return list(csv.DictReader(t,delimiter='\t'))
 result=[];counts=Counter()
 for region in sorted(maps):
  contacts=rows(region+'/ramp_connections.tsv.gz')
  for p in rows(region+'/interchange_paths.tsv.gz'):
   ramps=list(map(int,p['ramp_features'].split(','))); incoming=int(p['incoming_feature']); outgoing=int(p['outgoing_feature'])
   starts=[c for c in contacts if (int(c['joint']),int(c['from_feature']),int(c['to_feature']))==(int(p['entry_joint']),incoming,ramps[0])]
   ends=[c for c in contacts if (int(c['joint']),int(c['from_feature']),int(c['to_feature']))==(int(p['exit_joint']),ramps[-1],outgoing)]
   for a in starts or [None]:
    for b in ends or [None]:
     def key(c,side): return (region,int(c[side+'_feature']),int(c[side+'_segment']),int(c[side+'_forward'])) if c else None
     k1=key(a,'from');k2=key(b,'to'); hits=[evidence[k] for k in (k1,k2) if k in evidence and k[1] not in (3472,15497)]
     state='census_endpoint_match' if hits else 'unresolved';counts[state]+=1
     result.append(dict(region=region,**p,incoming_key=json.dumps(k1),outgoing_key=json.dumps(k2),census_ids=';'.join(hits),status=state,formal_ic='unresolved',authorization='none'))
 assert result and all(r['authorization']=='none' for r in result)
 with open(out/'candidates.csv','w') as f:
  w=csv.DictWriter(f,fieldnames=list(result[0]));w.writeheader();w.writerows(result)
 (out/'summary.json').write_text(json.dumps({'rows':len(result),'counts':counts,'old_tariff_version_rejected':260830,'regions':sorted(maps)},indent=2))
