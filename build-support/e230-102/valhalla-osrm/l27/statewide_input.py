"""Export existing immutable road DB as OSM XML, without regenerating DB."""
import argparse, sqlite3, json, os, sys, contextlib
from pathlib import Path
from xml.sax.saxutils import quoteattr
SOURCE='hokkaido-261028.osm.pbf'
def tags(f,raw):
    for k,v in json.loads(raw or '{}').items():
        f.write(f'<tag k={quoteattr(str(k))} v={quoteattr(str(v))}/>')
def export(db,out,relations):
    con=sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
    tmp=Path(str(out)+'.tmp'); counts={'nodes':0,'ways':0}
    with (contextlib.nullcontext(sys.stdout) if str(out)=='-' else tmp.open('w',encoding='utf8')) as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<osm version="0.6" generator="CB6">\n')
        for i,lat,lon,t in con.execute('select id,lat,lon,tags from nodes where src=? order by id',(SOURCE,)):
            if not (-90000000000<=lat<=90000000000 and -180000000000<=lon<=180000000000): raise ValueError('coordinate range')
            f.write(f'<node id="{i}" lat="{lat/1e9:.7f}" lon="{lon/1e9:.7f}" version="1">');tags(f,t);f.write('</node>\n');counts['nodes']+=1
        for i,refs,t in con.execute('select id,refs,tags from ways where src=? order by id',(SOURCE,)):
            f.write(f'<way id="{i}" version="1">')
            for n in json.loads(refs): f.write(f'<nd ref="{int(n)}"/>')
            tags(f,t);f.write('</way>\n');counts['ways']+=1
        import xml.etree.ElementTree as ET
        for _, el in ET.iterparse(relations,events=('end',)):
            if el.tag == 'relation':
                f.write(ET.tostring(el, encoding='unicode') + '\n'); el.clear()
        f.write('</osm>\n')
    con.close()
    if not all(counts.values()): raise ValueError('empty source')
    if str(out)!='-': os.replace(tmp,out)
    print(json.dumps(counts), file=sys.stderr)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('db');p.add_argument('out');p.add_argument('relations',type=Path);a=p.parse_args();export(a.db,a.out,a.relations)
