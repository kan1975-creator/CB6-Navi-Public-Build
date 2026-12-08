"""Align motorway feature endpoints using R2T signed witnesses and graph structure."""
from collections import defaultdict
from hashlib import sha256

def align(edges, ways):
    # Edge values are (road kind, one-way, segment count, first, last).
    pbf = {w:(int(v[1]),v[2]!='no',int(v[6]),v[7],v[8]) for w,v in ways.items()}
    mwm = {f:(rows[0][4],bool(rows[0][2]),len(rows),rows[0][5],rows[-1][6])
           for f,rows in edges.items() if rows[0][4]}
    def incidence(network, prefix):
        result = defaultdict(list)
        for key,(kind,one,n,a,b) in network.items():
            for side,(u,v) in enumerate(((a,b),(b,a))):
                if u == -1:
                    continue
                result[prefix,u].append(((kind,one,n,side if one else -1),(prefix,v)))
        return result
    graph = incidence(pbf,0) | incidence(mwm,1)
    labels = {u:"" for u in graph}
    unique = {}
    for depth in range(4):
        labels = {u:sha256(repr(sorted((desc,labels.get(v,"?")) for desc,v in arcs)).encode()).hexdigest()
                  for u,arcs in graph.items()}
        if depth >= 2:
            by_side = [defaultdict(list),defaultdict(list)]
            for (side,u),label in labels.items():
                by_side[side][label].append(u)
            for label,positions in by_side[0].items():
                joints = by_side[1][label]
                if len(positions)==len(joints)==1:
                    unique[joints[0]] = positions[0]

    anchors = defaultdict(set)
    for f,rows in edges.items():
        w = rows[0][7]
        if not w or rows[-1][7]!=w or len(rows)!=int(ways[abs(w)][6]) or any(r[7] not in (0,w) for r in rows):
            continue
        a,b = ways[abs(w)][7:9]
        if w<0:
            a,b=b,a
        for j,pt in ((rows[0][5],a),(rows[-1][6],b)):
            if j>=0:
                anchors[j].add(pt)
    # A signed R2T pair restricts a joint to actual source vertices. Multiple
    # independent incident ways often narrow this to exactly one coordinate.
    possible = {}
    shapes = {w:r[13].split(";") for w,r in ways.items()}
    for f,rows in edges.items():
        for _,seg,one,toll,kind,a,b,w in rows:
            if not w:
                continue
            points = shapes[abs(w)]
            if w<0:
                points = points[::-1]
            for joint,opts in ((a,points[:-1]),(b,points[1:])):
                if joint>=0:
                    if joint in possible:
                        possible[joint].intersection_update(opts)
                    else:
                        possible[joint] = set(opts)
    for j,opts in possible.items():
        if len(opts)==1:
            anchors[j].update(opts)
    known = {j:next(iter(s)) for j,s in anchors.items() if len(s)==1
             and (j not in possible or s<=possible[j])}
    # Reject graph labels at joints contradicted by geometry. Structural
    # matches can only expand outwards from a geographically anchored joint.
    lookup = defaultdict(list)
    for w,(kind,one,n,a,b) in pbf.items():
        lookup[a,b,kind,one,n].append(w)
        if not one:
            lookup[b,a,kind,one,n].append(-w)
    endpoints = defaultdict(list)
    for w,(kind,one,n,a,b) in pbf.items():
        endpoints[a,b,one].append(w)
        if not one:
            endpoints[b,a,one].append(-w)
    matches = {}
    while True:
        new = defaultdict(set)
        for f,rows in edges.items():
            kind,one,n,a,b = rows[0][4],bool(rows[0][2]),len(rows),rows[0][5],rows[-1][6]
            if a<0 or b<0 or (a not in known and b not in known):
                continue
            x,y = known.get(a,unique.get(a)),known.get(b,unique.get(b))
            if any(j in possible and pt not in possible[j] for j,pt in ((a,x),(b,y))):
                continue
            candidates = lookup.get((x,y,kind,one,n),[])
            if a in known and b in known:
                candidates = [w for w in endpoints.get((x,y,one),[])
                              if kind in (0,pbf[abs(w)][0])]
            if len(candidates)!=1:
                continue
            w = candidates[0]
            if any(r[7] and r[7]!=w for r in edges[f]):
                continue
            matches[f]=w
            new[a].add(x)
            new[b].add(y)
        more = {j:next(iter(s)) for j,s in new.items() if j not in known and len(s)==1 and not anchors[j] and (j not in possible or s<=possible[j])}
        if not more:
            structural = {}
            for f,(kind,one,n,a,b) in mwm.items():
                if f in matches or a not in unique or b not in unique:
                    continue
                x,y = unique[a],unique[b]
                if any(j in possible and pt not in possible[j] for j,pt in ((a,x),(b,y))):
                    continue
                candidates = lookup.get((x,y,kind,one,n),[])
                if len(candidates)==1 and all(r[7] in (0,candidates[0]) for r in edges[f]):
                    structural[f]=candidates[0]
            return matches,known,structural
        known.update(more)

def segment_matches(edges,ways,known):
    # Intersect source-coordinate constraints at BOTH ends, including internal
    # MWM vertices with no routing joint. A simplification spanning several
    # ways is deliberately left unresolved.
    shapes = {w:r[13].split(";") for w,r in ways.items()}
    pair = defaultdict(set)
    for w,points in shapes.items():
        for a,b in zip(points,points[1:]):
            pair[a,b].add(w)
            pair[b,a].add(-w)
    possible = {j:{p} for j,p in known.items()}
    def vertex(j,f,i):
        return j if j>=0 else (f,i)
    for f,rows in edges.items():
        for _,s,one,toll,kind,a,b,w in rows:
            if not w:
                continue
            pts = shapes[abs(w)]
            if w<0:
                pts = pts[::-1]
            for key,opts in ((vertex(a,f,s),pts[:-1]),(vertex(b,f,s+1),pts[1:])):
                if key in possible:
                    possible[key].intersection_update(opts)
                else:
                    possible[key]=set(opts)
    # Contiguous runs of R2T pair witnesses form a sequence on a source way.
    # Filter windows by endpoint constraints before fixing vertex coordinates.
    import itertools
    for f,rows in edges.items():
        for w,group in itertools.groupby(rows,key=lambda r:r[7]):
            run=list(group)
            if not w:
                continue
            pts = shapes[abs(w)]
            if w<0:
                pts=pts[::-1]
            keys=[vertex(r[5],f,r[1]) for r in run]+[vertex(run[-1][6],f,run[-1][1]+1)]
            windows=[i for i in range(len(pts)-len(keys)+1)
                     if all(pts[i+k] in possible[key] for k,key in enumerate(keys))]
            if len(windows)==1:
                i=windows[0]
                for k,key in enumerate(keys):
                    possible[key].intersection_update([pts[i+k]])
    matches={}
    for f,rows in edges.items():
        for _,s,one,toll,kind,a,b,w in rows:
            if w:
                continue
            starts=possible.get(vertex(a,f,s),())
            ends=possible.get(vertex(b,f,s+1),())
            if len(starts)!=1 or len(ends)!=1:
                continue
            hits=pair.get((next(iter(starts)),next(iter(ends))),())
            if len(hits)==1:
                matches[f,s]=next(iter(hits))
    return matches
