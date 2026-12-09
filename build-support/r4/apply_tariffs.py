"""R4 exact directional evidence application; unresolved/conflicting edges stay unknown."""
import csv,gzip,json,sys
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"r2u"))
from boundaries import rules
root=Path(sys.argv[1])
maps=json.loads((root/"maps.json").read_text())
assert len(maps)==4 and all(x["version"]==261101 for x in maps.values())
ways={}
with gzip.open(Path(__file__).resolve().parents[1]/"r2u/ways.tsv.gz","rt") as src:
    for r in csv.reader(src,delimiter="\t"):
        ways[int(r[0])]=r
total=Counter()
for country in maps:
    folder=root/country
    counts=Counter()
    with gzip.open(folder/"roads.txt.gz","rt") as src,gzip.open(folder/"tariff.tsv.gz","wt") as dst,gzip.open(folder/"unknown.tsv.gz","wt") as unresolved:
        print("feature segment forward way orientation status rule",file=dst)
        print("feature segment forward way orientation reason",file=unresolved)
        for line in src:
            f,s,one,toll,kind,a,b,way=map(int,line.split())
            for d in range(one,2):
                signed=way if d else -way
                w=abs(signed)
                orientation=int(signed>0) if w else -1
                r=ways.get(w)
                status="unknown"
                proof="-"
                reason="missing_exact_directional_evidence"
                if kind==0 and not toll:
                    status="ordinary"
                elif r and int(r[1])==kind and (orientation or r[2]=="no"):
                    ids=[int(i) for i in r[11 if orientation else 12].split(",") if i]
                    states={rules[i][0] for i in ids}
                    if len(states)==1:
                        candidate=next(iter(states))
                        if not (candidate=="free" and (toll or r[3]=="yes") or candidate=="paid" and r[3]=="no"):
                            status=candidate
                            proof=",".join(map(str,ids))
                        else:
                            reason="conflicting_toll_evidence"
                    elif len(states)>1:
                        reason="conflicting_official_rules"
                if status=="unknown" and toll and not (r and (r[3]=="no" or any(rules[int(i)][0]=="free" for i in r[11 if orientation else 12].split(",") if i))):
                    status="paid"
                    proof="MWM_NATIVE_TOLL"
                counts[status]+=1
                print(f,s,d,w,orientation,status,proof,file=dst)
                if status=="unknown":
                    print(f,s,d,w,orientation,reason,file=unresolved)
    total.update(counts)
    print(country,dict(counts))
(root/"r4-tariff-summary.json").write_text(json.dumps(dict(total),indent=2))
print(dict(total))
if total["unknown"]:
    raise SystemExit("R4 completion gate: unresolved directional tariffs remain")
