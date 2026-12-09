import sqlite3,sys
c=sqlite3.connect(sys.argv[1]);c.execute('pragma foreign_keys=on')
with c:
 c.execute('''create table if not exists official_key_tariff(region text,version integer,feature integer,segment integer,forward integer,fare text not null check(fare in ('paid','free')),official_id text not null references current_official_tariff(id),primary key(region,version,feature,segment,forward),foreign key(region,version,feature,segment,forward) references map_candidate(region,version,feature,segment,forward))''')
 c.execute('''insert or ignore into official_key_tariff select distinct g.region,g.version,g.feature,g.segment,g.forward,'free','otonaka-opening' from corridor_key_review g join map_candidate k using(region,version,feature,segment,forward) join motorroad_candidate m using(way) where g.version=261101 and g.corridor_id='otonaka-main' and m.name='音中道路' and m.highway='motorway' and not exists(select 1 from provisional p where p.region=g.region and p.version=g.version and p.feature=g.feature and p.segment=g.segment and p.forward=g.forward and p.native_toll=1)''')
 c.execute('''create view if not exists official_key_pending as select k.* from map_candidate k left join official_key_tariff t using(region,version,feature,segment,forward) where k.version=261101 and t.official_id is null''')
 assert c.execute('pragma integrity_check').fetchone()==('ok',)
 assert not c.execute('pragma foreign_key_check').fetchall()
print('applied',c.execute('select fare,count(*) from official_key_tariff group by fare').fetchall())
print('pending',c.execute('select count(*) from official_key_pending').fetchone()[0])
