import sqlite3,sys
c=sqlite3.connect(sys.argv[1]); c.execute('pragma foreign_keys=on')
with c:
 c.execute('''create table if not exists corridor_rule_binding(rule text primary key, official_id text not null references current_official_tariff(id))''')
 c.executemany('insert or ignore into corridor_rule_binding values(?,?)',[('5','nexco-4'),('8','nexco-3')])
 c.execute('''insert or ignore into official_key_tariff select p.region,p.version,p.feature,p.segment,p.forward,t.fare,t.id from provisional p join corridor_rule_binding b on b.rule=p.rule join current_official_tariff t on t.id=b.official_id join map_candidate k using(region,version,feature,segment,forward) where p.version=261101 and p.status=t.fare and p.kind=1 and p.way>0''')
 assert not c.execute('pragma foreign_key_check').fetchall()
print(c.execute('select fare,count(*) from official_key_tariff group by fare').fetchall())
