"""Additive motorroad inventory from existing OSM GeoJSONSeq export.
Never classify fares from OSM tags. Input must include all highway ways,
not only motorway/motorway_link. Retain original geometry and direction tags.
"""
import json,sys,sqlite3
db=sqlite3.connect(sys.argv[2])
db.execute("""CREATE TABLE IF NOT EXISTS motorroad_candidate(
 way INTEGER PRIMARY KEY, highway TEXT NOT NULL, motorroad TEXT, toll TEXT,
 oneway TEXT, name TEXT, ref TEXT, geometry TEXT NOT NULL, tags TEXT NOT NULL)""")
db.execute("CREATE TABLE IF NOT EXISTS motorroad_direction(way INTEGER, forward INTEGER, PRIMARY KEY(way,forward), FOREIGN KEY(way) REFERENCES motorroad_candidate(way))")
db.execute("PRAGMA foreign_keys=ON")
n=0
for line in open(sys.argv[1]):
    item=json.loads(line.lstrip("\x1e"))
    p=item["properties"]
    tags=p.get("other_tags") or ""
    if isinstance(tags,str):
        import re
        tags=dict(re.findall(r'"([^"]+)"=>"([^"]*)"',tags))
    p={**tags,**{k:v for k,v in p.items() if v is not None}}
    highway=p.get("highway","")
    if highway not in ("motorway","motorway_link") and p.get("motorroad")!="yes" and not (p.get("toll") not in (None,"","no") or any(k.startswith("toll:") for k in p)): continue
    w=int(p["osm_id"])
    db.execute("INSERT OR REPLACE INTO motorroad_candidate VALUES (?,?,?,?,?,?,?,?,?)",(w,highway,p.get("motorroad"),p.get("toll"),p.get("oneway"),p.get("name"),p.get("ref"),json.dumps(item["geometry"]),json.dumps(p,ensure_ascii=False)))
    db.execute("DELETE FROM motorroad_direction WHERE way=?",(w,))
    # Unknown direction is deliberately not converted into legal movement.
    one=p.get("oneway")
    directions=(1,) if one in ("yes","1","true") else (0,) if one=="-1" else (0,1) if one=="no" else ()
    db.executemany("INSERT INTO motorroad_direction VALUES (?,?)",[(w,d) for d in directions])
    n+=1
db.commit()
print("candidate ways",n)
print("non-motorway candidates",db.execute("SELECT count(*) FROM motorroad_candidate WHERE highway NOT IN ('motorway','motorway_link')").fetchone()[0])
print("unresolved direction",db.execute("SELECT count(*) FROM motorroad_candidate c WHERE NOT EXISTS(SELECT 1 FROM motorroad_direction d WHERE d.way=c.way)").fetchone()[0])
db.close()
