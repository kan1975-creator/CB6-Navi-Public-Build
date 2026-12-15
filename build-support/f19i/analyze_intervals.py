#!/usr/bin/env python3
"""F19I offline diagnostic of NEW natural-route replay TSV; no map/index mutation."""
import argparse,csv,json,math
from collections import defaultdict
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("segments",type=Path)
p.add_argument("output",type=Path)
a=p.parse_args()
prev={}
rows=[]
totals=defaultdict(lambda: [0.,0.,0])
with a.segments.open() as f:
    for r in csv.DictReader(f,delimiter="\t"):
        route=r["route"]
        d,t=float(r["cumulative_metres"]),float(r["cumulative_seconds"])
        ordinal=int(r["ordinal"])
        old=prev.get(route)
        prev[route]=(d,t,ordinal)
        if old is None: continue
        dm,dt=d-old[0],t-old[1]
        if not all(map(math.isfinite,(dm,dt))) or dm<0 or dt<0: raise ValueError("invalid cumulative values")
        contiguous=ordinal==old[2]+1
        rows.append(dict(route=route,ordinal=ordinal,region=r["region"],feature=r["feature"],segment=r["segment"],forward=r["forward"],road_options=r["road_options"],metres=dm,seconds=dt,effective_kmh=3.6*dm/dt if dt>0 else None,contiguous=contiguous))
        if contiguous:
            k=(route,r["region"],r["feature"],r["forward"])
            v=totals[k];v[0]+=dm;v[1]+=dt;v[2]+=1
if not rows: raise ValueError("no diagnostic intervals")
a.output.mkdir(parents=True,exist_ok=True)
with (a.output/"intervals.tsv").open("w") as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter="\t");w.writeheader();w.writerows(rows)
(a.output/"features.json").write_text(json.dumps([dict(route=k[0],region=k[1],feature=k[2],forward=k[3],metres=v[0],seconds=v[1],intervals=v[2],effective_kmh=3.6*v[0]/v[1] if v[1]>0 else None) for k,v in totals.items()],indent=2))
(a.output/"limitations.txt").write_text("Effective interval time includes possible penalties. Noncontiguous intervals cannot be attributed to one segment. Road class, speed attributes, surface, traffic, weight and individual penalties require native instrumentation; do not infer them from these TSVs. No product speed changes authorized by this report alone.\n")
