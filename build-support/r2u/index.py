"""Produce the R2U directional tariff index from the two pinned R2T artifacts."""
import csv
import gzip
import json
import math
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path
from boundaries import rules
from match import align, segment_matches

base, paths, out = map(Path,sys.argv[1:])
out.mkdir(parents=True,exist_ok=True)
here = Path(__file__).parent
ways = {int(r[0]):r for r in csv.reader(gzip.open(here/"ways.tsv.gz","rt"),delimiter="\t")}
places = dict(csv.reader((here/"junctions.tsv").open(),delimiter="\t"))
catalog = json.loads((base/"maps.json").read_text())
shutil.copy2(base/"maps.json",out/"maps.json")
summary = Counter()
directions = defaultdict(set)
outcomes = defaultdict(Counter)
movements = Counter()
coverage = defaultdict(set)
original_candidates = set()
labels = {}
for line in (here.parent/"r2t/candidate_shapes.tsv").read_text().splitlines():
    w,status,*_ = line.split()
    labels[int(w)] = status

def heading(row,at,enter):
    if at not in row[7:9] or row[7]==row[8]:
        return None
    other = row[9] if at==row[7] else row[10]
    x,y = map(int,at.split(","))
    a,b = map(int,other.split(","))
    dx,dy = (a-x)*math.cos(math.radians(y/1e7)),b-y
    if not dx and not dy:
        return None
    return math.degrees(math.atan2(dx,dy))+(180 if enter else 0)

for country,metadata in catalog.items():
    dest = out/country
    dest.mkdir(exist_ok=True)
    with gzip.open(paths/country/"interchange_paths.tsv.gz","rt") as stream:
        routes = list(csv.DictReader(stream,delimiter="\t"))
    needed = {int(row[k]) for row in routes for k in ("incoming_feature","outgoing_feature")}
    edges = defaultdict(list)
    with gzip.open(base/country/"roads.txt.gz","rb") as data:
        for line in data:
            r = tuple(map(int,line.split()))
            if r[4] or r[3] or r[7] or r[0] in needed:
                edges[r[0]].append(r)
    matches,coords,structural = align(edges,ways)
    # Kind zero includes structures whose MWM type differs from OSM. Read
    # adjacent features around coordinate anchors before segment alignment.
    extra = set()
    with gzip.open(base/country/"roads.txt.gz","rb") as data:
        for line in data:
            f,s,one,toll,kind,a,b,w = map(int,line.split())
            if f not in edges and (a in coords or b in coords):
                extra.add(f)
    if extra:
        with gzip.open(base/country/"roads.txt.gz","rb") as data:
            for line in data:
                if int(line.split(None,1)[0]) in extra:
                    r=tuple(map(int,line.split()))
                    edges[r[0]].append(r)
    segments = segment_matches(edges,ways,coords)
    with gzip.open(dest/"topology_candidates.tsv.gz","wt") as stream:
        print("feature signed_way",file=stream)
        for f,w in sorted(structural.items()):
            print(f,w,file=stream)
            coverage[abs(w)].add("unanchored_topology_candidate")
    with gzip.open(dest/"tariff.tsv.gz","wt",compresslevel=5) as stream:
        print("feature segment forward source_way source_forward status official_rule",file=stream)
        for f,rows in edges.items():
            for _,s,one,toll,kind,a,b,direct in rows:
                w = direct or segments.get((f,s),0) or matches.get(f,0)
                if direct:
                    original_candidates.add(abs(direct))
                if not (kind or toll or w):
                    continue
                for forward in range(one,2):
                    ow = int(bool(forward)==(w>0)) if w else -1
                    status,rule = "unknown","-"
                    if w:
                        src = ways[abs(w)]
                        directions[abs(w)].add((country,f))
                        coverage[abs(w)].add("geometry" if direct else "anchored_graph")
                        proof = src[11 if ow else 12]
                        if proof and src[1]=="1" and kind in (0,1):
                            ids = proof.split(",")
                            states = {rules[int(i)][0] for i in ids}
                            if len(states)==1:
                                state = states.pop()
                                if not ((state=="free" and (toll or src[3]=="yes")) or (state=="paid" and src[3]=="no")):
                                    status,rule = state,proof
                        outcomes[abs(w)][status]+=1
                    summary[status]+=1
                    summary["mwm_paid"]+=bool(toll)
                    print(f,s,forward,abs(w),ow,status,rule,file=stream)
    # Ordinary directions inherit their keys and MWM toll flag verbatim.
    inherited = json.loads((paths/"summary.json").read_text())["regions"][country]["direction_keys"]
    subtotal = sum((2-r[2]) for rows in edges.values() for r in rows if r[4] or r[3] or r[7] or segments.get((r[0],r[1])) or matches.get(r[0]))
    summary["ordinary"] += inherited-subtotal
    shutil.copyfile(base/country/"index.txt.gz",dest/"base_index.txt.gz")
    with gzip.open(dest/"movements.tsv.gz","wt") as stream:
        writer = csv.writer(stream,delimiter="\t",lineterminator="\n")
        writer.writerow([*routes[0],"incoming_segment_directions","outgoing_segment_directions","junction","interpretation"])
        for row in routes:
            sides = []
            road_ids = []
            names = set()
            joints = []
            for incoming,which,jkey in ((True,"incoming_feature","entry_joint"),(False,"outgoing_feature","exit_joint")):
                f,j = int(row[which]),int(row[jkey])
                joints.append(coords.get(j))
                if coords.get(j) in places:
                    names.add(places[coords[j]])
                keys,ids = [],set()
                for _,s,one,_,_,a,b,direct in edges[f]:
                    for forward in range(one,2):
                        start,end = (a,b) if forward else (b,a)
                        if (end if incoming else start)==j:
                            keys.append(f"{s}:{forward}")
                            ids.add(abs(direct or segments.get((f,s),0) or matches.get(f,0)))
                sides.append(",".join(keys))
                road_ids.append(ids)
            if not all(sides):
                raise ValueError("R2U movement has no direction")
            label = row["class"]
            if label=="mainline_to_mainline":
                label = "unresolved_mainline"
                if all(len(ids)==1 and 0 not in ids for ids in road_ids):
                    left,right = [ways[next(iter(ids))] for ids in road_ids]
                    roads = [r[4].split(";")[0] for r in (left,right)]
                    angles = [heading(r,j,enter) for r,j,enter in zip((left,right),joints,(True,False))]
                    if all(roads) and roads[0]!=roads[1] and any("JCT" in n for n in names):
                        label = "named_jct_transfer"
                    elif roads[0] and roads[0]==roads[1] and None not in angles and abs((angles[0]-angles[1]+180)%360-180)>=145:
                        label = "opposite_direction_return"
            movements[label]+=1
            writer.writerow([*row.values(),*sides,"|".join(sorted(names)),label])
with (out/"ways.tsv").open("w") as stream:
    writer = csv.writer(stream,delimiter="\t",lineterminator="\n")
    writer.writerow(["osm_way","osm_toll","original_label","road_name","matched_features","method","source_forward_official_rules","source_reverse_official_rules","official_free_keys","official_paid_keys","unknown_keys"])
    for w,v in ways.items():
        writer.writerow([w,v[3],labels.get(w,""),v[4],len(directions[w]),",".join(sorted(coverage[w])),v[11],v[12],*(outcomes[w][s] for s in ("free","paid","unknown"))])
def count(w):
    o = outcomes[w]
    if o["free"] and not o["paid"] and not o["unknown"]:
        return "all_matched_keys_free"
    return "partly_free" if o["free"] else "unresolved"
source_provisional = Counter()
for w,label in labels.items():
    if label=="provisional":
        r = ways[w]
        flags = r[11:13] if r[2]=="no" else [r[11]]
        valid = all(flag and all(rules[int(i)][0]=="free" for i in flag.split(",")) for flag in flags)
        source_provisional["free" if valid else "unknown"] += 1
summary["total"] = sum(summary[k] for k in ("ordinary","free","paid","unknown"))
result = dict(directions=summary,provisional_source_ways=source_provisional,movements=movements,provisional_matched_directions=Counter(count(w) for w in labels if labels[w]=="provisional"),
              toll_no_ways=sum(v[3]=="no" for v in ways.values()),toll_no_matched=sum(v[3]=="no" and bool(directions[w]) for w,v in ways.items()),
              toll_no_extra_topology_candidates=sum(v[3]=="no" and not directions[w] and bool(coverage[w]) for w,v in ways.items()),
              formerly_unmatched_recovered=sorted(w for w in labels if w not in original_candidates and directions[w]),
              remaining_without_candidate=[w for w in labels if not directions[w]],
              sources=[dict(index=i,status=s,route=r,stations=st.split(),url=u) for i,(s,r,st,u) in enumerate(rules)])
if summary["total"]!=8177090 or sum(movements.values())!=1347 or result["toll_no_ways"]!=1816:
    raise ValueError("Incomplete R2U output")
(out/"summary.json").write_text(json.dumps(result,ensure_ascii=False,indent=2))
print(json.dumps({k:v for k,v in result.items() if k!="sources"}))
