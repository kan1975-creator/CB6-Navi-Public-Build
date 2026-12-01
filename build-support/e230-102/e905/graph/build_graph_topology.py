#!/usr/bin/env python3
"""Isolated offline extension; requires inherited B21 CSV and matching distribution DB.
Never run on device. No deletion of inherited rows. Uncertain candidates stay independent.
"""
import argparse,csv,collections,math,re,sqlite3,json,pathlib
MOTOR=set('motorway trunk primary secondary tertiary unclassified residential living_street service motorway_link trunk_link primary_link secondary_link tertiary_link'.split())
def decode(s): return re.sub(r'%([0-9a-fA-F]+)%',lambda m:chr(int(m[1],16)),s)
def parse(line):
 f=line.rstrip().split(' '); d={x[0]:x[1:] for x in f[1:] if x}; t={decode(k):decode(v) for x in d.get('T','').split(',') if '=' in x for k,v in [x.split('=',1)]}; return int(f[0][1:]),d,t
def dist(a,b):
 p,q=map(math.radians,(a[0],b[0])); return 12742000*math.asin(min(1,math.sqrt(math.sin((p-q)/2)**2+math.cos(p)*math.cos(q)*math.sin(math.radians(a[1]-b[1])/2)**2)))
def corridor(t): return ('name',t['name'].strip()) if t.get('name','').strip() else ('ref',t['ref']) if t.get('ref') else None
def build(roads,db,baseline,output,signal_opl,tag_evidence):
 with open(baseline,newline='') as f: reader=csv.DictReader(f); fields=reader.fieldnames; rows={int(r['member_id']):r for r in reader}
 with sqlite3.connect(pathlib.Path(db).resolve().as_uri()+'?mode=ro',uri=True) as c:
  tables={r[0] for r in c.execute("select name from sqlite_master where type='table'")}
  if 'signals' in tables: query="select id,latitude,longitude from signals where source_type='osm' and osm_type='node' and id=osm_id"
  elif 'signal_classification' in tables: query="select osm_node_id,latitude,longitude from signal_classification"
  else: raise ValueError('Unsupported source schema')
  signals={i:(a,b) for i,a,b in c.execute(query)}
 coords={}; g=collections.defaultdict(set); arcs=collections.defaultdict(set); crossings=collections.defaultdict(set); crossing_nodes={}; buttons=set()
 with open(signal_opl) as f:
  for line in f:
   if line.startswith('n'):
    i,d,t=parse(line)
    if t.get('button_operated')=='yes':buttons.add(i)
 with open(tag_evidence,newline='') as f:
  for row in csv.DictReader(f):
   if row['button_operated']=='yes':buttons.add(int(row['signal_osm_node_id']))
 with open(roads) as f:
  for line in f:
   if not line.startswith(('n','w')):continue
   i,d,t=parse(line)
   if line.startswith('n'):
    if d.get('x') and d.get('y'):coords[i]=(float(d['y']),float(d['x']))
    if t.get('button_operated')=='yes':buttons.add(i)
    continue
   ns=[int(n[1:]) for n in d.get('N','').split(',') if n.startswith('n')]
   if t.get('footway')=='crossing' and t.get('crossing:signals')=='yes':
    crossing_nodes[i]=set(ns)&signals.keys()
    for n in crossing_nodes[i]:crossings[n].add(i)
   if t.get('highway') not in MOTOR or any(t.get(k) in ('no','private') for k in ('motor_vehicle','motorcar','vehicle','access')):continue
   key=corridor(t)
   for a,b in zip(ns,ns[1:]):
    if a==b:continue
    g[a].add(b);g[b].add(a)
    if key and t.get('oneway') in ('yes','1','true'):arcs[a,b].add(key)
    if key and t.get('oneway')=='-1':arcs[b,a].add(key)
 def valid(n):return n in signals and n in coords and dist(signals[n],coords[n])<=.5
 def root(n):return int(rows[n]['center_id']) if n in rows else n
 def walk(a,b,limit):
  path=[a]; length=0; keys=None
  while b not in path and a in coords and b in coords and len(path)<=64:
   length+=dist(coords[a],coords[b]); keys=set(arcs.get((a,b),())) if keys is None else keys.intersection(arcs.get((a,b),()))
   if length>limit:return None
   path.append(b)
   if len(g[b])>=3:return b,length,keys,path
   if len(g[b])!=2:return None
   a,b=b,next(iter(g[b]-{a}))
  return None
 # Directed four-corner rings with alternating two distinct corridor identities.
 links=collections.defaultdict(list)
 relevant=set()
 for n in signals:
  if not valid(n):continue
  if len(g.get(n,()))>=3:relevant.add(n)
  for y in g.get(n,()):
   w=walk(n,y,100)
   if w:relevant.add(w[0])
 frontier=set(relevant)
 for _ in range(3):
  nxt=set()
  for a in frontier:
   for b in g[a]:
    w=walk(a,b,100)
    if w and len(w[2])==1:nxt.add(w[0])
  frontier=nxt-relevant;relevant.update(nxt)
 for a in relevant:
  if len(g[a])<3:continue
  for b in g[a]:
   w=walk(a,b,100)
   if w and len(w[2])==1:links[a].append(w)
 rings={}
 for a in links:
  for b,l1,k1,p1 in links[a]:
   for c,l2,k2,p2 in links.get(b,[]):
    if c==a or k1==k2:continue
    for d,l3,k3,p3 in links.get(c,[]):
     if d in (a,b,c) or k3!=k1:continue
     for e,l4,k4,p4 in links.get(d,[]):
      if e!=a or k4!=k2 or l1+l2+l3+l4>300:continue
      ring=frozenset((a,b,c,d)); interior=set(p1+p2+p3+p4)
      if any(dist(coords[x],coords[y])>100 for x in ring for y in ring):continue
      if ring in rings and rings[ring]!=interior:rings[ring]=None
      else:rings.setdefault(ring,interior)
 overlap=collections.Counter(n for interior in rings.values() if interior for n in interior)
 changes=[]; ring_owner={}
 groups=collections.defaultdict(set)
 for n in rows:groups[root(n)].add(n)
 def merge_members(ids,r,reason):
  if r not in ids or not all(valid(n) for n in ids):return False
  if any(not groups.get(root(n),{n})<=ids for n in ids):return False
  old_roots={root(n) for n in ids}
  if r not in rows:
   a,b=signals[r];rows[r]=dict(member_id=str(r),center_id=str(r),member_lat=str(a),member_lon=str(b),center_lat=str(a),center_lon=str(b))
  rr=rows[r]; ca,cb=rr['member_lat'],rr['member_lon']
  for n in ids:
   a,b=signals[n];rows[n]=dict(member_id=str(n),center_id=str(r),member_lat=str(a),member_lon=str(b),center_lat=ca,center_lon=cb)
   changes.append((n,r,reason))
  for k in old_roots:groups.pop(k,None)
  groups[r]=set(ids)
  return True
 def add(n,r,reason):
  if n in rows or not valid(n):return
  rr=rows[r]; rows[n]=dict(member_id=str(n),center_id=str(r),member_lat=str(signals[n][0]),member_lon=str(signals[n][1]),center_lat=rr['center_lat'],center_lon=rr['center_lon']);changes.append((n,r,reason));groups[r].add(n)
 for ring,interior in rings.items():
  if not interior or any(overlap[n]!=1 for n in interior):continue
  anchors={n for n in interior if valid(n) and n not in buttons}
  if len(anchors)<2:continue
  roots={root(n) for n in anchors}
  if len(roots)==1 and next(iter(roots)) in rows:
   r=next(iter(roots))
   if not groups[r]<=interior or groups[r]&buttons:continue
  else:
   # Only merge complete groups whose members are inside this exact ring.
   members=set().union(*(groups.get(k,{k}) for k in roots))|anchors
   if not members<=interior or members&buttons:continue
   center=tuple(sum(coords[n][i] for n in ring)/len(ring) for i in (0,1))
   r=min(anchors,key=lambda n:(dist(coords[n],center),n))
   if not merge_members(members,r,'directed_ring'):continue
  for n in interior:ring_owner[n]=r
 def branch_candidates(n):
  return {y for y in g[n] if len(g[y])>=3 and y in rows and valid(y) and dist(coords[n],coords[y])<=25}
 proposals={}
 for n in crossings:
  if n in rows or not valid(n) or n in buttons or len(g[n])!=2:continue
  ring_roots={ring_owner[y] for y in g[n] if y in ring_owner}
  if len(ring_roots)==1:proposals[n]=next(iter(ring_roots));continue
  if ring_roots:continue
  bs=branch_candidates(n)
  if len(bs)!=1:continue
  y=next(iter(bs)); other=next(iter(g[n]-{y})); w=walk(n,other,25)
  # Missing path evidence is not proof of absence: explicitly traverse other side.
  prev=n; cur=other; length=0; seen={n}; safe=False
  while cur not in seen and cur in coords and prev in coords:
   length+=dist(coords[prev],coords[cur])
   if length>25:safe=True;break
   if len(g[cur])!=2:break
   seen.add(cur);prev,cur=cur,next(iter(g[cur]-{prev}))
  if safe:proposals[n]=root(y)
 for n,r in proposals.items():
  peers=set().union(*(crossing_nodes[w] for w in crossings[n]))
  if any(p in buttons or (p in proposals and proposals[p]!=r) or (p in rows and root(p)!=r) or (p not in rows and p not in proposals) for p in peers):continue
  add(n,r,'crossing_connection')
 # Midblock crossing: exact shared way, no existing group rewrite, no
 # intersection within the guard distance on either motor-road approach.
 def clear_approach(n,y):
  prev=n;cur=y;length=0;seen={n}
  while cur not in seen and prev in coords and cur in coords:
   length+=dist(coords[prev],coords[cur])
   if length>25:return True
   if len(g[cur])!=2:return False
   seen.add(cur);prev,cur=cur,next(iter(g[cur]-{prev}))
  return False
 # Non-crossing vehicle candidates: unique first branch, bounded road path,
 # and an explicitly clear opposite approach. Never rewrite existing groups.
 for n in signals:
  if n in rows or n in crossings or n in buttons or not valid(n) or len(g[n])!=2:continue
  if n in ring_owner:
   add(n,ring_owner[n],'ring_interior_connection');continue
  candidates=[]
  for y in g[n]:
   w=walk(n,y,25)
   if w and w[0] in rows and valid(w[0]):candidates.append((y,root(w[0])))
  if len(candidates)!=1:continue
  y,r=candidates[0]
  if all(clear_approach(n,z) for z in g[n]-{y}):add(n,r,'unique_motor_branch')
 for way,ids in crossing_nodes.items():
  if len(ids)<2 or any(n in buttons or n in rows or not valid(n) or crossings[n]!={way} or len(g[n])!=2 or not all(clear_approach(n,y) for y in g[n]) for n in ids):continue
  r=min(ids)
  merge_members(ids,r,'isolated_crossing_way')
 with open(output,'w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows.values())
 return {'added':changes,'ring_review':[sorted(r) for r in rings if len({root(n) for n in r})>1]}
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('roads');p.add_argument('source_db');p.add_argument('output_or_baseline');p.add_argument('output',nargs='?')
 p.add_argument('--signal-opl');p.add_argument('--tag-evidence');p.add_argument('--baseline')
 a=p.parse_args()
 baseline=pathlib.Path(a.baseline or (a.output_or_baseline if a.output else pathlib.Path(__file__).with_name('cb6_graph_topology.csv')))
 output=pathlib.Path(a.output or a.output_or_baseline)
 def asset(explicit,name):
  if explicit: candidates=[pathlib.Path(explicit)]
  else: candidates=[pathlib.Path(a.roads).resolve().parent/name,pathlib.Path(a.source_db).resolve().parent/name,pathlib.Path(__file__).resolve().parent/name]
  found=list(dict.fromkeys(x.resolve() for x in candidates if x.is_file()))
  if len(found)!=1: p.error('Missing or ambiguous asset: '+name+'; specify explicit path')
  return found[0]
 signal_opl=asset(a.signal_opl,'signal_v3_261001_signals.opl')
 tag_evidence=asset(a.tag_evidence,'signal_v3_261001_tag_evidence.csv')
 if not baseline.is_file():p.error('Missing baseline CSV')
 if output.resolve()==baseline.resolve() or output.exists():p.error('Output must be new and distinct from baseline')
 print(json.dumps(build(a.roads,a.source_db,baseline,output,signal_opl,tag_evidence)))
