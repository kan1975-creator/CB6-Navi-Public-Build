"""Resolve exact signalized crossing sites in the inherited engine coverage."""
import argparse
import csv
import json
import sqlite3
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

SOURCE = 'hokkaido-261028.osm.pbf'
MOTOR = {'motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'unclassified',
         'residential', 'living_street', 'service', 'road'}
MOTOR |= {road + '_link' for road in MOTOR}
NON_MOTOR = {'footway', 'pedestrian', 'path', 'cycleway', 'steps', 'bridleway',
             'corridor', 'platform', 'construction', 'proposed'}


def values(value):
    return {part.strip() for part in (value or '').split(';') if part.strip()}


def explicitly_closed(tags):
    # Do not infer closure when a conditional or directional override exists.
    keys = ('motorcar', 'motor_vehicle', 'vehicle', 'access')
    if any(k.startswith(tuple(x + ':' for x in keys)) for k in tags):
        return False
    for key in keys:
        if key in tags:
            return values(tags[key]) == {'no'}
    return False


def records(path):
    with path.open(newline='', encoding='utf-8') as stream:
        return list(csv.DictReader(stream))


def engine_segments(base):
    valhalla = {int(row['way']) for path in sorted(base.glob('edges-*.csv'))
                for row in records(path) if row['way'] != '0'}
    observed = defaultdict(set)
    for row in records(base / 'resolved.csv'):
        nodes = json.loads(row['osm_nodes'])
        candidates = json.loads(row['segment_way_candidates'])
        if len(candidates) != len(nodes) - 1:
            raise ValueError('Misaligned OSRM segment evidence')
        for u, v, ways in zip(nodes, nodes[1:], candidates):
            if u != v and len(ways) == 1 and ways[0] in valhalla:
                observed[u].add(ways[0])
                observed[v].add(ways[0])
    return observed


def resolve(db, base, output):
    rows = records(base / 'topology.csv')
    centers = {r['member_id']: r['center_id'] for r in records(base / 'existing-centers.csv')}
    area = ET.parse(base / 'supplemented.osm')
    included = {int(w.get('id')) for w in area.findall('way')}
    refs = {int(w.get('id')): [int(nd.get('ref')) for nd in w.findall('nd')]
            for w in area.findall('way')}
    observed = engine_segments(base)
    signals = {int(r['osm_id']): r['member_id'] for r in rows if r['osm_type'] == 'node'
               and 'traffic_signals' in values(json.loads(r['source_tags']).get('highway'))}
    points = {n for r in rows for n in ([int(r['osm_id'])] if r['osm_type'] == 'node'
                                        else refs[int(r['osm_id'])])}
    roads = defaultdict(set)
    unknown = defaultdict(set)
    closed = defaultdict(set)
    # Audit every source way touching a candidate node, including slice boundaries.
    for wid, raw_refs, raw_tags in db.execute('select id,refs,tags from ways where src=?', (SOURCE,)):
        hits = points.intersection(json.loads(raw_refs))
        if not hits:
            continue
        tags = json.loads(raw_tags)
        kinds = values(tags.get('highway'))
        if not kinds or kinds <= NON_MOTOR:
            continue
        for node in hits:
            if kinds <= MOTOR and explicitly_closed(tags) and wid not in observed[node]:
                closed[node].add(wid)
            else:
                (roads if kinds <= MOTOR else unknown)[node].add(wid)

    result = []
    for row in rows:
        oid, member = int(row['osm_id']), row['member_id']
        tags = json.loads(row['source_tags'])
        way = row['osm_type'] == 'way'
        nodes = set(refs[oid] if way else [oid])
        road_nodes = {n for n in nodes if roads[n]}
        uncovered = set().union(*(unknown[n] | (roads[n] - (observed[n] & included)) for n in nodes))
        closed_ways = set().union(*(closed[n] for n in nodes))
        target = ''
        reason = 'NO_EXACT_CONTROL_IDENTITY'
        if uncovered:
            reason = 'INCOMPLETE_ENGINE_COVERAGE'
        elif closed_ways:
            reason = 'CLOSED_ROAD_CONTROL_IDENTITY_UNPROVEN'
        elif way and values(tags.get('highway')) == {'footway'} and tags.get('crossing') == 'traffic_signals':
            if len(road_nodes) == 1 and len(nodes.intersection(signals)) == 1:
                node = next(iter(road_nodes))
                if node in signals:
                    target = signals[node]
                    reason = 'SAME_CROSSING_AND_VEHICLE_SIGNAL_NODE'
        elif not way and oid in signals and centers[member] == member and road_nodes:
            target, reason = member, 'EXISTING_SELF_ANCHOR'
        if target and (centers[target] not in ('', target) or centers[member] not in ('', target)):
            target, reason = '', 'EXISTING_CENTER_CONFLICT'
        result.append(dict(member_id=member, osm_type=row['osm_type'], osm_id=oid,
                           existing_center=centers[member], confirmed_site=target, reason=reason,
                           uncovered_ways=json.dumps(sorted(uncovered)),
                           closed_ways=json.dumps(sorted(closed_ways))))
    # Store only exact shared-site assignments and their required root rows.
    mapping = {r['member_id']: r['confirmed_site'] for r in result if r['confirmed_site']}
    for anchor in tuple(mapping.values()):
        if mapping.setdefault(anchor, anchor) != anchor:
            raise ValueError('Conflicting root')
    for record in result:
        member = record['member_id']
        if member in mapping and not record['confirmed_site']:
            record.update(confirmed_site=mapping[member], reason='EXACT_CROSSING_ROOT')
    output.mkdir(parents=True, exist_ok=True)
    with (output / 'membership.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=result[0])
        writer.writeheader()
        writer.writerows(result)
    with (output / 'membership-delta.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['member_id','center_id'])
        writer.writerows((m, c) for m,c in sorted(mapping.items()) if centers[m] != c)
    summary = dict(candidates=len(rows), confirmed=sum(bool(r['confirmed_site']) for r in result),
                   delta_rows=sum(centers[m] != c for m,c in mapping.items()),
                   reasons=dict(Counter(r['reason'] for r in result)))
    (output / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('database', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    with sqlite3.connect(args.database.resolve().as_uri() + '?mode=ro&immutable=1', uri=True) as connection:
        resolve(connection, Path(__file__).resolve().parent / 'evidence', args.output)
