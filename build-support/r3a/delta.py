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
# Enumerate directed source paths, including unclassified alternatives.
graph=defaultdict(list)
cells=defaultdict(set)
for (a,b),ids in pairs.items():
    for w,d in ids:
        if not d and ways[w][2]!="no": continue
        graph[a].append((b,w,d))
        cells[a[0]//100,a[1]//100].add(a)
        cells[b[0]//100,b[1]//100].add(b)
def near(p,limit):
    return {q for x in range(p[0]//100-1,p[0]//100+2) for y in range(p[1]//100-1,p[1]//100+2) for q in cells[x,y] if max(abs(p[0]-q[0]),abs(p[1]-q[1]))<=limit}
def chain(a,b,limit):
    dx,dy=b[0]-a[0],b[1]-a[1]
    length=dx*dx+dy*dy
    if length<=16*limit*limit: return None
    ends=near(b,limit)
    def projection(p):
        return (p[0]-a[0])*dx+(p[1]-a[1])*dy
    def corridor(p):
        return abs((p[0]-a[0])*dy-(p[1]-a[1])*dx)<=limit*math.sqrt(2*length) and -limit*math.sqrt(2*length)<=projection(p)<=length+limit*math.sqrt(2*length)
    stack=[(p,(),frozenset([p])) for p in near(a,limit)]
    results=set()
    visits=0
    while stack:
        p,path,seen=stack.pop()
        visits+=1
        if visits>4096 or len(path)>128: return None
        if p in ends and path:
            results.add(path)
            if len(results)>1: return None
            continue
        for q,w,d in graph[p]:
            if q not in seen and corridor(q) and projection(q)>projection(p):
                stack.append((q,path+((p,q,w,d),),seen|{q}))
    return next(iter(results)) if len(results)==1 else None
counts=Counter()
audit=Counter()
changes=[]
for country in json.loads((prior/"maps.json").read_text()):
    limit=json.loads((prior/"r2y_calibration.json").read_text())[country+"_limit_units"]
    geometry={}
    with gzip.open(coords/(country+".coordinates.txt.gz"),"rt") as stream:
        for line in stream:
            f,s,one,toll,kind,j1,j2,lat1,lon1,lat2,lon2=line.split()
            geometry[int(f),int(s)]=(int(one),int(toll),int(kind),(round(float(lon1)*1e7),round(float(lat1)*1e7)),(round(float(lon2)*1e7),round(float(lat2)*1e7)))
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
                if kind==1 and (d=="1" or not one):
                    route=chain(a,b,limit)
                    if route and len(route)>1:
                        audit["unique_chains"]+=1
                        ids={(wid,direction) for _,_,wid,direction in route}
                        proofs=set()
                        states=set()
                        valid=(w=="0" or (int(w),int(ow)) in ids)
                        for wid,direction in ids:
                            r=ways[wid]
                            proof=r[11 if direction else 12]
                            if r[1]!="1" or not proof: valid=False; break
                            for i in proof.split(","):
                                state=rules[int(i)][0]
                                states.add(state)
                                proofs.add(int(i))
                                if (state=="free" and (toll or r[3]=="yes")) or (state=="paid" and r[3]=="no"): valid=False
                        if valid and len(states)==1:
                            status=next(iter(states))
                            rule=",".join(map(str,sorted(proofs)))
                            # A multi-way proof cannot be represented as a single source Way.
                            w,ow=(tuple(map(str,next(iter(ids)))) if len(ids)==1 else ("0","-1"))
                            changes.append([country,f,s,d,status,rule,json.dumps(route)])
            counts[status]+=1
            dst.write(line if status==old else " ".join((f,s,d,w,ow,status,rule))+"\n")
    temp.replace(path)
assert sum(counts.values())==36037
assert counts["free"]>=2145 and counts["paid"]>=9727
assert counts["unknown"]+len(changes)==24165
with (out/"r3a_delta.tsv").open("w") as stream:
    writer=csv.writer(stream,delimiter="\t")
    writer.writerow(["country","feature","segment","forward","status","official_rule","directed_source_chain"])
    writer.writerows(changes)
summary=json.loads((prior/"summary.json").read_text())
summary["directions"].update(counts)
summary["r3a_updates"]=len(changes)
(out/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2))
print(json.dumps({"directions":dict(counts),"updates":len(changes),"audit":dict(audit)}))
