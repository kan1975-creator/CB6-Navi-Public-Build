"""Resolve engine IDs against the fixed source and retain ambiguous memberships."""
import argparse
import csv
import gzip
import json
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

SOURCE = 'hokkaido-261028.osm.pbf'
MOTOR = {'motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'unclassified',
         'residential', 'living_street', 'service', 'road'}
MOTOR |= {road + '_link' for road in MOTOR}
NON_MOTOR = {'footway','pedestrian','path','cycleway','steps','bridleway','corridor','platform','construction','proposed'}


def read_only(path):
    return sqlite3.connect(path.resolve().as_uri() + '?mode=ro&immutable=1', uri=True)


def records(path):
    with path.open(newline='') as stream:
        yield from csv.DictReader(stream)


def baseline(path):
    with gzip.open(path, 'rt') as inp:
        return {int(r['member_id']):int(r['center_id']) for r in csv.DictReader(inp)}


def road_index(db, inventory):
    control, crossing = {}, {}
    for member, typ, oid in inventory:
        if typ == 'node':
            rec = db.execute('select tags from nodes where src=? and id=?',(SOURCE,oid)).fetchone()
            if rec and 'traffic_signals' in json.loads(rec[0]).get('highway','').split(';'):
                control[oid] = member
        elif typ == 'way':
            rec = db.execute('select refs,tags from ways where src=? and id=?',(SOURCE,oid)).fetchone()
            if rec:
                tags = json.loads(rec[1])
                if tags.get('highway')=='footway' and tags.get('crossing')=='traffic_signals':
                    crossing[member] = set(json.loads(rec[0]))
    points = set(control)
    for ns in crossing.values():
        points.update(ns)
    incident, references, segments, uncertain = defaultdict(set), {}, defaultdict(set), set()
    for way, raw, attributes in db.execute('select id,refs,tags from ways where src=?',(SOURCE,)):
        ns = json.loads(raw)
        hits = points.intersection(ns)
        if not hits:
            continue
        tags = json.loads(attributes)
        kinds = set(filter(None, tags.get('highway','').split(';')))
        if not kinds or kinds <= NON_MOTOR:
            continue
        if not kinds <= MOTOR:
            uncertain.update(hits)
        for n in hits:
            incident[n].add(way)
        references[way] = set(ns)
        for a,b in zip(ns,ns[1:]):
            if a!=b and (a in points or b in points):
                segments[min(a,b),max(a,b)].add(way)
    return control, crossing, incident, references, segments, uncertain


def endpoints(row):
    return ((int(row['level']),int(row['tile']),int(row['start'])),
            (int(row['end_level']),int(row['end_tile']),int(row['end'])))


def valhalla(path, refs, incident):
    # A graph key contains hierarchy level, tile and tile-local node index.
    # Distinct source ways sharing exactly one OSM node identify that endpoint.
    grouped = defaultdict(set)
    visible = set()
    internals = defaultdict(set)
    for row in records(path):
        way = int(row['way'])
        if way not in refs:
            continue
        visible.add(way)
        for key in endpoints(row):
            grouped[key].add(way)
            if row["internal"]=="1":
                internals[key].add(way)
    mapped = {}
    for key, ways in grouped.items():
        if len(ways)<2:
            continue
        common = set.intersection(*(refs[w] for w in ways))
        if len(common)==1:
            n = next(iter(common))
            if n in incident:
                mapped[key] = n
    internal_at = defaultdict(set)
    for key,ways in internals.items():
        if key in mapped:
            internal_at[mapped[key]].update(ways)
    return visible, mapped, internal_at


def osrm(path, segments, visible):
    observed, merge = defaultdict(set), defaultdict(set)
    for r in records(path):
        n = int(r['osm_node'])
        sides = []
        for field in ('osm_shape_a','osm_shape_b'):
            ns = list(map(int,r[field].split(';')))
            if not ns or ns[0]!=n:
                raise ValueError('OSRM shape starts at a different intersection')
            first = None
            for a,b in zip(ns, ns[1:]):
                if a==b:
                    continue
                ways = segments.get((min(a,b),max(a,b)), ())
                way = next(iter(ways)) if len(ways)==1 else 0
                if first is None:
                    first = way
                if way in visible:
                    observed[a].add(way)
                    observed[b].add(way)
            sides.append(first)
        if r['merge']=='1' and all(w in visible for w in sides) and sides[0]!=sides[1]:
            merge[n].add(tuple(sorted(sides)))
    return observed, merge


def main(args):
    with read_only(args.inventory) as db:
        inventory = list(db.execute('select id,osm_type,osm_id from signals order by id'))
    centers = baseline(args.baseline)
    if set(centers)!={m for m,_,_ in inventory} or any(centers.get(c)!=c for c in centers.values()):
        raise ValueError('Signal inventory and Android baseline do not match')
    with read_only(args.roads) as db:
        controls,crossings,incident,refs,segments,uncertain = road_index(db,inventory)
    visible,mapped,internal_at = valhalla(args.edges,refs,incident)
    observed,merges = osrm(args.calls,segments,visible)
    if not observed or not mapped:
        raise ValueError('No usable engine evidence')
    graph_nodes = set(mapped.values())
    roots = Counter(centers.values())
    inherited = {int(r["member_id"]):int(r["center_id"]) for r in records(args.inherited)}
    out=args.output
    out.mkdir(parents=True,exist_ok=True)
    with (out/'valhalla-node-map.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['level','tile','index','osm_id'])
        for key,n in sorted(mapped.items()):w.writerow([*key,n])
    counts = Counter()
    with (out/'membership.csv').open('w',newline='') as f, (out/'delta.csv').open('w',newline='') as d:
        w=csv.writer(f); delta=csv.writer(d)
        w.writerow(['member_id','baseline_center','center_id','decision','osrm_merge_pairs','valhalla_internal_ways'])
        delta.writerow(['member_id','center_id'])
        for member,typ,oid in inventory:
            center = centers[member]
            ns = crossings.get(member,set())
            road_nodes = {n for n in ns if incident.get(n)}
            target = center
            reason = 'KEEP_EXISTING'
            if len(road_nodes)==1 and not ns.intersection(uncertain):
                n=next(iter(road_nodes))
                if n in graph_nodes and n in controls and ns.intersection(controls)=={n} and incident[n]<=observed.get(n,set()):
                    anchor=controls[n]
                    if center==member and roots[member]==1 and centers[anchor]==anchor:
                        target=anchor
                        reason='EXACT_CONTROLLED_CROSSING'
            if member in inherited:
                prior=inherited[member]
                if prior==center:
                    target,reason=center,'INHERITED'
                elif centers.get(prior)==prior and center==member and roots[member]==1:
                    target,reason=prior,'INHERITED_EXACT_SITE'
                else:
                    target,reason=center,'BASELINE_CONFLICT'
            evidence_nodes = ns if typ=='way' else {oid}
            pairs = [(n,*p) for n in sorted(evidence_nodes) for p in sorted(merges.get(n,()))]
            internal = sorted({w for n in evidence_nodes for w in internal_at.get(n,())})
            w.writerow([member,center,target,reason,json.dumps(pairs),json.dumps(internal)])
            counts[reason]+=1
            if target!=center:
                delta.writerow([member,target])
    print(json.dumps(dict(counts=counts,mapped_valhalla_nodes=len(mapped),osrm_nodes=len(observed))))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for arg in ('roads','inventory','baseline','edges','calls','inherited','output'):
        parser.add_argument(arg,type=Path)
    main(parser.parse_args())
