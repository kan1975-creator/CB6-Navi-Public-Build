import sqlite3,sys,hashlib
from pathlib import Path
c=sqlite3.connect(sys.argv[1]);c.execute('pragma foreign_keys=on')
r=c.execute("select source_url,source_sha256,effective_date,locator from tariff_observation where id='otonaka-opening'").fetchone()
assert hashlib.sha256(Path(sys.argv[2]).read_bytes()).hexdigest()==r[1]
with c:
 c.execute('insert into source values(?,?,?,?,?)',('otonaka-opening',*r))
 c.execute('insert into route values(?,?,?,?)',('otonaka','音中道路','北海道開発局','otonaka-opening'))
 c.execute("create table official_corridor(id text primary key,route_id text references route(id),start_name text not null,end_name text not null,fare text check(fare in ('free','paid')),source_id text references source(id),length_m integer not null)")
 c.execute('insert into official_corridor values(?,?,?,?,?,?,?)',('otonaka-main','otonaka','音威子府IC','中川IC','free','otonaka-opening',19000))
 c.execute("create table corridor_key_review as select g.region,g.version,g.feature,g.segment,g.forward,g.way,'otonaka-main' as corridor_id from geometry_exact_candidate g join motorroad_candidate m using(way) where m.name='音中道路' and m.highway='motorway' and g.version=261101")
 assert c.execute('pragma integrity_check').fetchone()==('ok',)
 assert not c.execute('pragma foreign_key_check').fetchall()
print('official corridors',c.execute('select count(*) from official_corridor').fetchone()[0])
print('review keys',c.execute('select count(*) from corridor_key_review').fetchone()[0])
print('formal mappings',c.execute('select count(*) from mapping').fetchone()[0])
