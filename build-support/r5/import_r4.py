"""Import existing R4 audit as provisional evidence, never as official tariff truth."""
import sqlite3,zipfile,gzip,io,json,sys
from pathlib import Path
inventory,audit,out=map(Path,sys.argv[1:])
db=sqlite3.connect(out)
db.executescript(Path(__file__).with_name("master.sql").read_text())
db.executescript("""
CREATE TABLE provisional(region TEXT,version INTEGER,feature INTEGER,segment INTEGER,forward INTEGER,way INTEGER,orientation INTEGER,kind INTEGER,native_toll INTEGER,status TEXT,rule TEXT,PRIMARY KEY(region,version,feature,segment,forward));
CREATE TABLE receipt(name TEXT PRIMARY KEY,content TEXT);
""")
with zipfile.ZipFile(inventory) as inv,zipfile.ZipFile(audit) as au:
    maps=json.loads(inv.read("maps.json"))
    assert len(maps)==4 and all(m["version"]==261101 for m in maps.values())
    for name in ("maps.json","summary.json","catalog-receipt.json"):
        db.execute("INSERT INTO receipt VALUES (?,?)",(name,inv.read(name).decode()))
    for region in maps:
        def rows(z,name):
            return io.TextIOWrapper(gzip.GzipFile(fileobj=z.open(region+"/"+name)))
        with rows(inv,"roads.txt.gz") as roads,rows(au,"tariff.tsv.gz") as tariffs:
            next(tariffs)
            for line in roads:
                f,s,one,toll,kind,a,b,w=map(int,line.split())
                for d in range(one,2):
                    tf,ts,td,way,ori,status,rule=next(tariffs).split()
                    assert (f,s,d)==tuple(map(int,(tf,ts,td)))
                    if kind or toll or status!="ordinary":
                        key=(region,261101,f,s,d)
                        db.execute("INSERT INTO map_candidate VALUES (?,?,?,?,?)",key)
                        db.execute("INSERT INTO provisional VALUES (?,?,?,?,?,?,?,?,?,?,?)",(*key,int(way),int(ori),kind,toll,status,rule))
            assert next(tariffs,None) is None
db.commit()
print(db.execute("SELECT status,count(*) FROM provisional GROUP BY status").fetchall())
print("Unmapped candidates:",db.execute("SELECT count(*) FROM unmapped").fetchone()[0])
db.close()
