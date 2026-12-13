import csv,zipfile,gzip,io,json,sys
from pathlib import Path
from shapely.geometry import shape,LineString,Point
from shapely.ops import transform,unary_union
from pyproj import Transformer
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
with zipfile.ZipFile(root/'CB6_F08H.zip') as z: rows=list(csv.DictReader(z.read('candidates.csv').decode().splitlines()))
rows=[r for r in rows if r['indirect_status']=='structural_overlap'];assert len(rows)==16
wanted={}
for r in rows:
 region=r['region']; wanted.setdefault(region,set()).update(map(int,r['ramp_features'].split(',')))
geo={}; wgs=Transformer.from_crs(4326,32654,always_xy=True).transform; jgd=Transformer.from_crs(4612,32654,always_xy=True).transform
with zipfile.ZipFile(root/'CB6_16312997258.zip') as z:
 maps=json.loads(z.read('maps.json'))
 for region,ids in wanted.items():
  assert maps[region]['version']==261101
  with z.open(region+'/geometry.txt.gz') as f,gzip.GzipFile(fileobj=f) as g:
   for line in g:
    a=line.split();k=int(a[0]);
    if k in ids:geo.setdefault((region,k),[]).append(transform(wgs,LineString([(float(a[3]),float(a[4])),(float(a[5]),float(a[6]))])))
# N13 road class 1 and toll code 1/2; proximity is not legal ramp membership.
lines={1:[],2:[]}
with zipfile.ZipFile(root/'CB6_F07K_N13.zip') as z:
 for n in z.namelist():
  if not n.endswith('_GEOJSON.zip'):continue
  with zipfile.ZipFile(io.BytesIO(z.read(n))) as inner:
   d=json.loads(inner.read(next(x for x in inner.namelist() if x.endswith('.geojson'))))
   for f in d['features']:
    p=f['properties']; code=str(p['N13_007'])
    if str(p['N13_002'])=='1' and code in ('1','2'):lines[int(code)].append(transform(jgd,shape(f['geometry'])))
from shapely.strtree import STRtree
import shapely
assert int(shapely.__version__.split('.')[0])>=2
trees={k:STRtree(v) for k,v in lines.items()}
for r in rows:
 ids=list(map(int,r['ramp_features'].split(','))); segs=[s for k in ids for s in geo.get((r['region'],k),[])]; pts=[s.interpolate(i/4,normalized=True) for s in segs for i in range(5)]
 r['geometry_features_found']=sum((r['region'],k) in geo for k in ids);r['sample_count']=len(pts)
 for code in (1,2):
  ds=[p.distance(lines[code][trees[code].nearest(p)]) for p in pts] if lines[code] else []
  r[f'code{code}_within25m']=sum(d<=25 for d in ds);r[f'code{code}_max_m']=round(max(ds),3) if ds else ''
 r['formal_ic']='unresolved';r['authorization']='none';r['reason']='proximity_not_legal_boundary_or_directed_ramp_membership'
 assert r['authorization']=='none'
with (out/'audit.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
print('rows',len(rows),'features',len(geo),'complete_geometry',sum(r['geometry_features_found']==len(r['ramp_features'].split(',')) for r in rows),'formal_new',0)
