import collections
import gzip
import json
from pathlib import Path

out = Path("evidence")
all_ways = {int(line.split()[0]) for line in Path("build-support/r2t/candidate_shapes.tsv").read_text().splitlines()}
matched = set()
summary = {}
for path in sorted(Path("maps").glob("*.mwm")):
    name = path.stem
    folder = out / name
    toll = collections.Counter()
    joints = collections.defaultdict(lambda: [set(), set()])
    with (folder / "roads.txt").open() as edges:
        for line in edges:
            f,s,one,paid,kind,a,b,way = map(int,line.split())
            toll["paid" if paid else "unknown"] += 2-one
            if way:
                matched.add(abs(way))
            for forward in range(one,2):
                start,end = (a,b) if forward else (b,a)
                if start >= 0:
                    joints[start][1].add((kind,f,s,forward))
                if end >= 0:
                    joints[end][0].add((kind,f,s,forward))
    connections = collections.Counter()
    with gzip.open(folder/"ramp_connections.tsv.gz","wt") as dest:
        print("joint\tfrom_feature\tfrom_segment\tfrom_forward\tto_feature\tto_segment\tto_forward\tconnection",file=dest)
        for joint,(incoming,outgoing) in joints.items():
            for src in incoming:
                for dst in outgoing:
                    kinds = {src[0],dst[0]}
                    if 2 not in kinds or src[1] == dst[1]:
                        continue
                    label = "ramp_mainline" if 1 in kinds else "ramp_surface" if 0 in kinds else "ramp_ramp"
                    connections[label] += 1
                    print(joint,*src[1:],*dst[1:],label,sep="\t",file=dest)
    summary[name] = dict(direction_keys=sum(toll.values()),mwm_paid=toll["paid"],
                         unknown=toll["unknown"],verified_free=0,directed_ramp_contacts=dict(connections))
    for p in folder.glob("*.txt"):
        import shutil
        with p.open("rb") as source, gzip.open(str(p)+".gz","wb",compresslevel=4) as dest:
            shutil.copyfileobj(source,dest)
        p.unlink()
if len(summary)!=4 or any(x["direction_keys"]==0 for x in summary.values()):
    raise ValueError("four nonempty regions required")
result = dict(regions=summary, source_ways=len(all_ways), geometry_candidate_ways=len(matched),
              no_geometry_candidate=len(all_ways-matched), official_source_way_tolls_unresolved=len(all_ways),
              provisional_free_promoted=0)
(out/"summary.json").write_text(json.dumps(result,indent=2))
print(json.dumps(result))
