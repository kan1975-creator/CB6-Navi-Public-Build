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
counts=Counter()
changes=[]
for country in json.loads((prior/"maps.json").read_text()):
    geometry={}
    with gzip.open(coords/(country+".coordinates.txt.gz"),"rt") as stream:
        for line in stream:
            f,s,one,toll,kind,j1,j2,lat1,lon1,lat2,lon2=line.split()
            a=(round(float(lon1)*1e7),round(float(lat1)*1e7))
            b=(round(float(lon2)*1e7),round(float(lat2)*1e7))
            geometry[int(f),int(s)]=(int(one),int(toll),int(kind),a,b)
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
                candidates=pairs.get((a,b),set())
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
assert counts["free"]>=1558 and counts["paid"]>=218
assert counts["unknown"]+len(changes)==34261
with (out/"r2x_delta.tsv").open("w") as stream:
    writer=csv.writer(stream,delimiter="\t")
    writer.writerow(["country","feature","segment","forward","source_way","source_forward","status","official_rule"])
    writer.writerows(changes)
summary=json.loads((prior/"summary.json").read_text())
summary["directions"].update(counts)
summary["r2x_updates"]=len(changes)
(out/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2))
print(json.dumps({"directions":dict(counts),"updates":len(changes)}))
