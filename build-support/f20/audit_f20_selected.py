import csv,gzip,re,json,sys
from pathlib import Path
from collections import defaultdict
fare,membership,header,route=map(Path,sys.argv[1:5])
pattern=r'\{"([^"\n]+)",(\d+),(\d+),(true|false)\}'
def keys(s): return {(r,int(f),int(i),int(d=='true')) for r,f,i,d in re.findall(pattern,s)}
h=header.read_text(); free=keys(membership.read_text())|keys(h.split('kF10Free[]')[1].split('};')[0]); paid=keys(h.split('kF10Paid[]')[1].split('};')[0]); assert len(free)==798 and len(paid)==39 and not free&paid
rows=list(csv.DictReader(route.open(),delimiter='\t')); wanted={(r['region'],int(r['feature']),int(r['segment']),int(r['forward'])) for r in rows}; found={}
for region in {k[0] for k in wanted}:
 with gzip.open(fare/region/'tariff.tsv.gz','rt') as f:
  assert next(f).strip()=='feature segment forward way orientation status rule'
  for line in f:
   a,b,c,way,ori,status,rule=line.split(); k=(region,int(a),int(b),int(c))
   if k in wanted:
    assert k not in found; found[k]=(status,rule)
names=route.with_name('route_names.tsv'); links={r['ordinal']:r['is_link']=='1' for r in csv.DictReader(names.open(),delimiter='\t')} if names.exists() else {}
counts=defaultdict(lambda:dict(count=0,metres=0.0,seconds=0.0)); details=[]
for r in rows:
 k=(r['region'],int(r['feature']),int(r['segment']),int(r['forward'])); base,rule=found.get(k,('missing','-')); status='official_paid' if k in paid else 'official_free' if k in free else 'ordinary' if base=='ordinary' else base
 if k not in found: status='missing'
 if status=='free': status='uncertified_free'
 group=status+('_link' if links.get(r['ordinal']) else '')
 c=counts[group]; c['count']+=1;c['metres']+=float(r['interval_metres']);c['seconds']+=float(r['interval_seconds']);details.append(dict(r,base=base,rule=rule,classification=status,is_link=links.get(r['ordinal'])))
result=dict(official_free_keys=len(free),official_paid_keys=len(paid),groups=dict(counts),unmatched=len(wanted-found.keys()),bad=sum(v['count'] for k,v in counts.items() if k not in ('ordinary','ordinary_link','official_free','official_free_link')))
route.with_name('fare_audit_details.json').write_text(json.dumps(details,ensure_ascii=False));route.with_name('fare_audit_summary.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));sys.exit(bool(result['bad']))
