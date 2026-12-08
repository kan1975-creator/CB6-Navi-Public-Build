"""Conservative R2V candidate overlay; retain R2U official decisions."""
import csv,gzip,json,sys,shutil
from pathlib import Path
from collections import defaultdict,Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"r2u"))
from match import align
from boundaries import rules

def unique_chain(graph,start,end):
    # Only deterministic, non-branching directed chains; no guessed shortest path.
    if start==end: return None
    seen={start}; path=[]; u=start
    while len(path)<256:
        arcs=graph.get(u,[])
        if len(arcs)!=1: return None
        v,w,d=arcs[0]
        if v in seen: return None
        path.append((w,d)); seen.add(v)
        if v==end: return path
        u=v
    return None

def classify(chain,ways,toll):
    states=set(); proofs=set()
    for w,d in chain:
        r=ways[w]; proof=r[11 if d else 12]
        if r[1]!="1" or not proof: return "unknown","-"
        ids=proof.split(","); states.update(rules[int(i)][0] for i in ids)
        proofs.update(ids)
        if (r[3]=="yes" and "free" in states) or (r[3]=="no" and "paid" in states):
            return "unknown","-"
    if len(states)!=1 or (toll and "free" in states): return "unknown","-"
    return next(iter(states)),",".join(sorted(proofs,key=int))

def main():
    inventory,prior,out=map(Path,sys.argv[1:])
    shutil.copytree(prior,out)
    ways={int(r[0]):r for r in csv.reader(gzip.open(Path(__file__).resolve().parents[1]/"r2u/ways.tsv.gz","rt"),delimiter="\t")}
    graph=defaultdict(list)
    for w,r in ways.items():
        if r[1]!="1": continue
        pts=r[13].split(";")
        for a,b in zip(pts,pts[1:]):
            graph[a].append((b,w,1))
            if r[2]=="no": graph[b].append((a,w,0))
    counts=Counter(); candidates=Counter()
    for country in json.loads((prior/"maps.json").read_text()):
        edges=defaultdict(list)
        with gzip.open(inventory/country/"roads.txt.gz","rt") as src:
            for line in src:
                r=tuple(map(int,line.split()))
                if r[4] or r[3] or r[7]: edges[r[0]].append(r)
        _,coords,_=align(edges,ways)
        rows={(r[0],r[1]):r for rs in edges.values() for r in rs}
        target=out/country/"tariff.tsv.gz"
        tmp=target.with_name("tariff.new.gz")
        with gzip.open(target,"rt") as src,gzip.open(tmp,"wt") as dst,gzip.open(out/country/"r2v_candidates.tsv.gz","wt") as audit:
            print(next(src).rstrip(),file=dst)
            print("feature segment forward chain candidate_status rules",file=audit)
            for line in src:
                f,s,d,w,ow,status,proof=line.split()
                r=rows.get((int(f),int(s)))
                # Topology alone cannot establish MWM geometry. Record candidates only.
                if status=="unknown" and r and r[4]==1 and not r[7] and r[5]>=0 and r[6]>=0:
                    a,b=(r[5],r[6]) if d=="1" else (r[6],r[5])
                    if a in coords and b in coords:
                        chain=unique_chain(graph,coords[a],coords[b])
                        if chain:
                            state,ids=classify(chain,ways,r[3])
                            print(f,s,d,",".join(str(x)+":"+str(y) for x,y in chain),state,ids,file=audit)
                            candidates[state]+=1
                counts[status]+=1
                dst.write(line)
        tmp.replace(target)
    old=json.loads((prior/"summary.json").read_text())
    for state in ("free","paid","unknown"):
        if counts[state]!=old["directions"][state]: raise ValueError("R2U decisions changed")
    if sum(counts.values())+old["directions"]["ordinary"]!=8177090: raise ValueError("key count")
    (out/"r2v_summary.json").write_text(json.dumps({"preserved":counts,"candidates_only":candidates,"official_updates":0},indent=2))
if __name__=="__main__": main()
