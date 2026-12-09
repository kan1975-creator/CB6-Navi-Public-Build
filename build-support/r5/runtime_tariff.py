import sqlite3,sys
c=sqlite3.connect(sys.argv[1])
with c:
 c.execute('''CREATE VIEW IF NOT EXISTS runtime_tariff_261101 AS SELECT k.region,k.version,k.feature,k.segment,k.forward,CASE WHEN t.fare IS NOT NULL THEN t.fare WHEN p.native_toll=1 THEN 'paid' ELSE 'unknown' END AS fare,CASE WHEN t.fare IS NOT NULL THEN 'official' WHEN p.native_toll=1 THEN 'native' ELSE 'unresolved' END AS evidence FROM map_candidate k LEFT JOIN official_key_tariff t USING(region,version,feature,segment,forward) LEFT JOIN provisional p USING(region,version,feature,segment,forward) WHERE k.version=261101''')
 print(c.execute('select fare,evidence,count(*) from runtime_tariff_261101 group by 1,2').fetchall())
