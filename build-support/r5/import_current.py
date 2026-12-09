import sqlite3,sys
c=sqlite3.connect(sys.argv[1]);c.execute('pragma foreign_keys=on')
with c:
 c.execute("create table if not exists current_official_tariff(id text primary key,route text not null,start_name text not null,end_name text not null,fare text not null check(fare in ('paid','free')),source_url text not null,source_sha256 text,effective_date text,locator text,scope text)")
 c.execute("insert or replace into current_official_tariff select id,route,start_name,end_name,fare,source_url,source_sha256,effective_date,locator,scope from tariff_observation where fare in ('paid','free') and start_name is not null and end_name is not null and source_sha256 is not null")
 assert c.execute('pragma integrity_check').fetchone()==('ok',)
 assert not c.execute('pragma foreign_key_check').fetchall()
print(c.execute('select fare,count(*) from current_official_tariff group by fare').fetchall())
