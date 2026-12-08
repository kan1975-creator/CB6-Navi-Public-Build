import collections
import gzip
import json
from pathlib import Path

out = Path("evidence")
all_ways = {int(line.split()[0]) for line in Path("build-support/r2t/candidate_shapes.tsv").read_text().splitlines()}
matched = set()
summary = {}
catalog = json.loads((out / "maps.json").read_text())
for name in sorted(catalog):
    if catalog[name]["version"] != 260830:
        raise ValueError("mixed map versions")
    folder = out / name
    toll = collections.Counter()
    ramps = collections.defaultdict(set)
    joints = collections.defaultdict(lambda: [set(), set()])
    edges_path = folder / "roads.txt"
    stream = edges_path.open() if edges_path.exists() else gzip.open(folder/"roads.txt.gz","rt")
    with stream as edges:
        for line in edges:
            f,s,one,paid,kind,a,b,way = map(int,line.split())
            toll["paid" if paid else "unknown"] += 2-one
            if way:
                matched.add(abs(way))
            for forward in range(one,2):
                start,end = (a,b) if forward else (b,a)
                if kind == 2:
                    # Internal polyline vertices have no shared graph joint.
                    u = start if start >= 0 else (f, s if forward else s+1)
                    v = end if end >= 0 else (f, s+1 if forward else s)
                    ramps[u].add((v,f))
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
    movements = collections.Counter()
    with gzip.open(folder/"interchange_paths.tsv.gz","wt") as dest:
        print("class","entry_joint","incoming_feature","exit_joint","outgoing_feature","ramp_features",sep="\t",file=dest)
        for entry in ramps:
            if not isinstance(entry,int):
                continue
            beginnings = {(k,f) for k,f,_,_ in joints[entry][0] if k in (0,1)}
            if not beginnings:
                continue
            queue = collections.deque([entry])
            parent = {entry:None}
            while queue:
                u = queue.popleft()
                for v,link in sorted(ramps.get(u,()),key=lambda e:(str(e[0]),e[1])):
                    if v in parent:
                        continue
                    parent[v] = (u,link)
                    queue.append(v)
                    if not isinstance(v,int):
                        continue
                    ends = {(k,f) for k,f,_,_ in joints[v][1] if k in (0,1)}
                    for k1,f1 in beginnings:
                        for k2,f2 in ends:
                            if f1==f2 or k1+k2==0:
                                continue
                            label = "mainline_to_mainline" if k1==k2 else "entry" if k2 else "exit"
                            cursor, route = v,[]
                            while cursor != entry:
                                cursor,via = parent[cursor]
                                if not route or route[-1]!=via:
                                    route.append(via)
                            movements[label] += 1
                            print(label,entry,f1,v,f2,",".join(map(str,reversed(route))),sep="\t",file=dest)
    summary[name] = dict(direction_keys=sum(toll.values()),mwm_paid=toll["paid"],
                         unknown=toll["unknown"],verified_free=0,directed_ramp_contacts=dict(connections), structural_ic_jct_paths=dict(movements))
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
