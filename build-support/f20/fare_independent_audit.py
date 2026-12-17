#!/usr/bin/env python3
"""Independent, read-only tariff audit of directed route TSV (no search/replay)."""
import argparse, csv, gzip, re
from collections import Counter
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('base',type=Path);p.add_argument('f07r',type=Path)
p.add_argument('f10',type=Path);p.add_argument('route',type=Path)
a=p.parse_args()
pattern=r'\{"([^"]+)",(\d+),(\d+),(true|false)\}'
def keys(t):
    return {(r,int(f),int(s),d=='true') for r,f,s,d in re.findall(pattern,t)}
txt=a.f10.read_text()
free=keys(a.f07r.read_text()) | keys(txt.split('kF10Free[]',1)[1].split('kF10Paid[]',1)[0])
paid=keys(txt.split('kF10Paid[]',1)[1])
assert not free & paid
route=list(csv.DictReader(a.route.open(),delimiter='\t'))
wanted={(r['region'],int(r['feature']),int(r['segment']),r['forward']=='1') for r in route}
found={}
for region in {k[0] for k in wanted}:
    with gzip.open(a.base/region/'tariff.tsv.gz','rt') as f:
        next(f)
        for line in f:
            feature,seg,forward,*_,status,rule=line.split()
            key=region,int(feature),int(seg),forward=='1'
            if key in wanted:
                if key in found: raise RuntimeError('duplicate original key')
                found[key]=status
counts=Counter()
for r in route:
    k=r['region'],int(r['feature']),int(r['segment']),r['forward']=='1'
    if k in free: result='official_free'
    elif k in paid: result='blocked'
    elif found.get(k)=='ordinary' and not int(r['road_options'])&2: result='ordinary'
    else: result='blocked'
    counts[result]+=1
    if k not in found: counts['missing']+=1
print(dict(counts))
raise SystemExit(1 if counts['blocked'] or counts['missing'] else 0)
