import sqlite3,sys,collections
c=sqlite3.connect(sys.argv[1]);c.execute('pragma foreign_keys=on')
c.execute('create table directed_review(way integer,orientation integer,keys integer,verified_chain integer,structural_chain integer,primary key(way,orientation))')
groups=collections.defaultdict(set)
for r,f,s,d,w,o in c.execute('select region,feature,segment,forward,way,orientation from residual_geometry'):groups[w,o].add((r,f,s,d))
edges=list(c.execute('select * from residual_graph_edge'))
def chain(ks,allow_joint):
 a={k:set() for k in ks}; indeg=dict.fromkeys(ks,0)
 for r,f,s,d,nf,ns,nd,e in edges:
  u=(r,f,s,d);v=(r,nf,ns,nd)
  if u in ks and v in ks and (allow_joint or e=='same_feature_direction') and v not in a[u]:a[u].add(v);indeg[v]+=1
 if any(len(v)>1 for v in a.values()) or any(v>1 for v in indeg.values()):return 0
 starts=[k for k,v in indeg.items() if v==0]
 if len(starts)!=1:return 0
 seen=set();k=starts[0]
 while k not in seen:
  seen.add(k)
  if not a[k]:return int(seen==ks)
  k=next(iter(a[k]))
 return 0
for (w,o),ks in groups.items():c.execute('insert into directed_review values(?,?,?,?,?)',(w,o,len(ks),chain(ks,False),chain(ks,True)))
c.commit();print(c.execute('select count(*),sum(verified_chain),sum(structural_chain) from directed_review').fetchone());print(c.execute('pragma integrity_check').fetchone());print(c.execute('pragma foreign_key_check').fetchall())
