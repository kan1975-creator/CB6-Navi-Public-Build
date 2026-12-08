import csv,gzip,json,math,shutil,sys
from pathlib import Path
from collections import defaultdict,Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"r2u"))
from boundaries import rules
prior,coords,out=map(Path,sys.argv[1:])
shutil.copytree(prior,out)
ways={int(r[0]):r for r in csv.reader(gzip.open(Path(__file__).resolve().parents[1]/"r2u/ways.tsv.gz","rt"),delimiter="\t")}
# Exact endpoint correspondence at source precision; no nearest-road guessing.
pairs=defaultdict(set)
for w,r in ways.items():
    points=[tuple(map(int,p.split(","))) for p in r[13].split(";")]
    for a,b in zip(points,points[1:]):
        if a==b: continue
        pairs[a,b].add((w,1))
        pairs[b,a].add((w,0))
# Measure residuals on already identified source-way witnesses, without changing them.
source_endpoints=defaultdict(list)
grid=defaultdict(list)
for (a,b),ids in pairs.items():
    for w,d in ids:
        source_endpoints[w,d].append(((a,b),None))
        grid[a[0]//100,a[1]//100].append((a,b,w,d))
def nearby(a,b,limit):
    found={}
    for x in range(a[0]//100-1,a[0]//100+2):
        for y in range(a[1]//100-1,a[1]//100+2):
            for p,q,w,d in grid.get((x,y),()):
                err=max(abs(a[0]-p[0]),abs(a[1]-p[1]),abs(b[0]-q[0]),abs(b[1]-q[1]))
                if err<=limit:
                    found[w,d]=min(err,found.get((w,d),err))
    return found
residuals=[]
audit=Counter()
counts=Counter()
changes=[]
for country in json.loads((prior/"maps.json").read_text()):
    geometry={}
    joint_ids={}
    with gzip.open(coords/(country+".coordinates.txt.gz"),"rt") as stream:
        for line in stream:
            f,s,one,toll,kind,j1,j2,lat1,lon1,lat2,lon2=line.split()
            a=(round(float(lon1)*1e7),round(float(lat1)*1e7))
            b=(round(float(lon2)*1e7),round(float(lat2)*1e7))
            joint_ids[int(f),int(s)]=(int(j1),int(j2))
            geometry[int(f),int(s)]=(int(one),int(toll),int(kind),a,b)
    limit=json.loads((prior/"r2y_calibration.json").read_text())[country+"_limit_units"]
    assert limit in (13,14)
    joints=defaultdict(list)
    for key,(one,toll,kind,a,b) in geometry.items():
        j1,j2=joint_ids[key]
        for d in range(one,2):
            p,q,j,k=(a,b,j1,j2) if d else (b,a,j2,j1)
            if j>=0: joints[j].append((key,d,True,p,q))
            if k>=0: joints[k].append((key,d,False,p,q))
    path=out/country/"tariff.tsv.gz"
    temp=path.with_name("new.gz")
    with gzip.open(path,"rt") as src,gzip.open(temp,"wt") as dst:
        dst.write(next(src))
        for line in src:
            f,s,d,w,ow,status,rule=line.split()
            old=status
            if status=="unknown" and (int(f),int(s)) in geometry:
                one,toll,kind,a,b=geometry[int(f),int(s)]
                if d=="0": a,b=b,a
                candidates=nearby(a,b,limit) if limit else {}
                # Require a contiguous neighbouring segment on the same directed source way.
                # Shared source vertex is checked by the common observed MWM endpoint.
                supported=set()
                for wid,direction in candidates:
                    for offset in (-1,1):
                        other=geometry.get((int(f),int(s)+offset))
                        if other is None: continue
                        _,_,_,p,q=other
                        if d=="0": p,q=q,p
                        if not ({a,b}&{p,q}): continue
                        adjacent=nearby(p,q,limit)
                        if len(adjacent)==1 and (wid,direction) in adjacent:
                            supported.add((wid,direction))
                j,k=joint_ids[int(f),int(s)]
                if d=="0": j,k=k,j
                for joint,enter,vertex in ((j,False,a),(k,True,b)):
                    if joint<0: continue
                    for key,nd,starts,p,q in joints[joint]:
                        if key[0]==int(f) or starts!=enter: continue
                        if (p if starts else q)!=vertex: continue
                        adjacent=nearby(p,q,limit)
                        if len(adjacent)!=1: continue
                        aw,ad=next(iter(adjacent))
                        for wid,direction in candidates:
                            # Require a common actual source vertex, not merely nearby roads.
                            for (u,v),ids in source_endpoints.get((wid,direction),()):
                                if max(abs(u[0]-a[0]),abs(u[1]-a[1]),abs(v[0]-b[0]),abs(v[1]-b[1]))>limit: continue
                                for (x,y),_ in source_endpoints.get((aw,ad),()):
                                    if (v==x if enter else u==y) and max(abs(x[0]-p[0]),abs(x[1]-p[1]),abs(y[0]-q[0]),abs(y[1]-q[1]))<=limit:
                                        supported.add((wid,direction))
                if len(candidates)!=1 or set(candidates)!=supported:
                    candidates={}
                audit["supported"]+=bool(candidates)
                if len(candidates)==1 and kind==1 and (d=="1" or not one):
                    wid,direction=next(iter(candidates))
                    r=ways[wid]
                    proof=r[11 if direction else 12]
                    if r[1]=="1" and (direction or r[2]=="no") and proof and (w=="0" or (int(w)==wid and int(ow)==direction)):
                        states={rules[int(i)][0] for i in proof.split(",")}
                        if len(states)==1:
                            state=next(iter(states))
                            if not ((state=="free" and (toll or r[3]=="yes")) or (state=="paid" and r[3]=="no")):
                                w,ow,status,rule=str(wid),str(direction),state,proof
                                changes.append([country,f,s,d,w,ow,status,rule])
            counts[status]+=1
            dst.write(line if status==old else " ".join((f,s,d,w,ow,status,rule))+"\n")
    temp.replace(path)
assert sum(counts.values())==36037
assert counts["free"]>=2138 and counts["paid"]>=9429
assert counts["unknown"]+len(changes)==24470
with (out/"r2z_delta.tsv").open("w") as stream:
    writer=csv.writer(stream,delimiter="\t")
    writer.writerow(["country","feature","segment","forward","source_way","source_forward","status","official_rule"])
    writer.writerows(changes)
summary=json.loads((prior/"summary.json").read_text())
summary["directions"].update(counts)
summary["r2z_updates"]=len(changes)
(out/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2))
(out/"r2z_audit.json").write_text(json.dumps(dict(audit),indent=2))
print(json.dumps({"directions":dict(counts),"updates":len(changes),"calibration":dict(audit)}))
