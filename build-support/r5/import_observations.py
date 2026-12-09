"""Load archived observations into staging, without promoting incomplete evidence."""
import sqlite3,json,sys,zipfile
from pathlib import Path
archive,out=sys.argv[1:]
root=Path(__file__).parent
with zipfile.ZipFile(archive) as z:
    Path(out).write_bytes(z.read("staging/r5-staging.sqlite"))
    receipts=json.loads(z.read("evidence/receipts.json"))
db=sqlite3.connect(out)
db.execute("PRAGMA foreign_keys=ON")
db.execute("""CREATE TABLE IF NOT EXISTS tariff_observation(
 id TEXT PRIMARY KEY, route TEXT, start_name TEXT, end_name TEXT,
 fare TEXT, source_url TEXT, source_sha256 TEXT, effective_date TEXT,
 locator TEXT, scope TEXT, promotion_allowed INTEGER NOT NULL CHECK(promotion_allowed=0))""")
byurl={r["url"]:r for r in receipts}
byhash={r["sha256"]:r for r in receipts if r["sha256"]}
data=json.loads((root/"fare_table_observations.json").read_text())
receipt=byhash[data["source_sha256"]]
for i,o in enumerate(data["observations"]):
    db.execute("INSERT OR REPLACE INTO tariff_observation VALUES (?,?,?,?,?,?,?,?,?,?,0)",
      ("nexco-"+str(i),o["route"],o["from"],o["to"],o["fare"],receipt["url"],receipt["sha256"],data["effective_date"],data["locator"],o["scope"]))
for i,o in enumerate(json.loads((root/"e62_observations.json").read_text())["observations"]):
    r=byurl[o["source"]]
    db.execute("INSERT OR REPLACE INTO tariff_observation VALUES (?,?,?,?,?,?,?,?,?,?,0)",
      ("e62-"+str(i),o["route"],o.get("from",o.get("node")),o.get("to"),o.get("fare"),o["source"],r["sha256"],None,o.get("locator"),o.get("scope",o.get("restriction"))))
db.execute("INSERT OR REPLACE INTO tariff_observation VALUES (?,?,?,?,?,?,?,?,?,?,0)",
 ("hakodate-airport","国道278号","赤川IC","函館空港IC","free","https://www.hkd.mlit.go.jp/hk/release/mt6nfj000000dn1x-att/v151sd0000000iyt.pdf",None,"2021-03-28","開通資料・通行無料","mainline; archived bytes unavailable"))
db.commit()
print("observations",db.execute("SELECT count(*) FROM tariff_observation").fetchone()[0])
print("formal sections",db.execute("SELECT count(*) FROM section").fetchone()[0])
print("unmapped",db.execute("SELECT count(*) FROM unmapped").fetchone()[0])
db.close()
