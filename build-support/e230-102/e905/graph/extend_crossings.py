#!/usr/bin/env python3
"""Add explicit signalized crossing memberships; preserve inherited rows exactly.
All distribution IDs are eligible, regardless of signal type. Ambiguous links stay independent.
"""
import argparse,csv,sqlite3,pathlib,collections,zipfile,io
from build_graph_topology import parse,dist,MOTOR

def extend(db,opl,baseline,output):
    with sqlite3.connect(pathlib.Path(db).resolve().as_uri()+'?mode=ro',uri=True) as c:
        records={i:(kind,osm,(lat,lon)) for i,lat,lon,kind,osm in c.execute('SELECT id,latitude,longitude,osm_type,osm_id FROM signals')}
    by_osm=collections.defaultdict(list)
    for i,(kind,osm,xy) in records.items(): by_osm[kind,osm].append(i)
    with open(baseline,newline='') as f:
        reader=csv.DictReader(f); fields=reader.fieldnames; rows={int(r['member_id']):r for r in reader}
    ways={}; memberships=collections.defaultdict(set); coords={}; motor=set()
    with open(opl) as f:
        for line in f:
            if not line.startswith(('n','w')): continue
            osm,d,t=parse(line)
            if line.startswith('n'):
                if d.get('x') and d.get('y'): coords[osm]=(float(d['y']),float(d['x']))
                continue
            if t.get('highway') in MOTOR and not any(t.get(k) in ('no','private') for k in ('motor_vehicle','motorcar','vehicle','access')):
                motor.update(int(n[1:]) for n in d.get('N','').split(',') if n.startswith('n'))
            if not (t.get('crossing')=='traffic_signals' or t.get('crossing:signals')=='yes'): continue
            if not (t.get('footway')=='crossing' or t.get('highway')=='crossing'): continue
            nodes={int(n[1:]) for n in d.get('N','').split(',') if n.startswith('n')}
            ids=set(by_osm['way',osm])
            for n in nodes:
                ids.update(by_osm['node',n])
            ways[osm]=(ids,nodes)
            for i in ids: memberships[i].add(osm)
    added=0
    for way,(ids,nodes) in sorted(ways.items()):
        if not nodes & motor: continue
        if len(ids)<2 or any(memberships[i]!={way} for i in ids): continue
        # Require source node coordinate agreement; never infer membership from distance.
        if any(kind=='node' and (osm not in coords or dist(xy,coords[osm])>0.5) for kind,osm,xy in (records[i] for i in ids)): continue
        roots={int(rows[i]['center_id']) for i in ids if i in rows}
        if len(roots)>1: continue
        if roots:
            root=next(iter(roots)); rr=rows[root]
            if root not in ids or memberships[root]!={way}: continue
            ca,cb=rr['center_lat'],rr['center_lon']
        else:
            root=min(ids,key=lambda i:(records[i][0]!='node',i)); ca,cb=map(str,records[root][2])
        if memberships[root]!={way}: continue
        for i in sorted(ids):
            if i in rows: continue
            a,b=records[i][2]
            rows[i]=dict(member_id=str(i),center_id=str(root),member_lat=str(a),member_lon=str(b),center_lat=ca,center_lon=cb);added+=1
    with open(output,'x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows.values())
    return added
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('db');p.add_argument('opl');p.add_argument('baseline');p.add_argument('output');a=p.parse_args();print(extend(a.db,a.opl,a.baseline,a.output))
