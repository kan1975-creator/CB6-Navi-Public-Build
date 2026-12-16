#!/usr/bin/env python3
"""Read-only fixed CoMaps container/roadpenalty section decode of selected route.
Does not build any graph/index or mutate saved maps.
"""
import csv, collections, pathlib, struct, sys, json

TYPES={0:('none',0),1:('small_calming',3),2:('medium_calming',5),3:('large_calming',7),4:('gate',30),5:('uncontrolled_junction',5),6:('controlled_junction',10)}
def varuint(f):
    result=0
    for i in range(10):
        b=f.read(1)
        if not b:raise ValueError('truncated varint')
        result|=(b[0]&127)<<(7*i)
        if not b[0]&128:return result
    raise ValueError('invalid varint')
def read_car(mwm):
    with mwm.open('rb') as f:
        end=mwm.stat().st_size;off=struct.unpack('<Q',f.read(8))[0]
        if not 8<=off<end:raise ValueError('invalid table offset')
        f.seek(off);n=varuint(f);tags={}
        if n>10000:raise ValueError('invalid tag count')
        for _ in range(n):
            name=f.read(varuint(f)).decode();pos=varuint(f);size=varuint(f)
            if name in tags or pos+size>off:raise ValueError('invalid section')
            tags[name]=(pos,size)
        pos,size=tags['roadpenalty'];f.seek(pos);data=f.read(size)
    num=struct.unpack_from('<I',data,0)[0]
    if not 3<=num<=16:raise ValueError('invalid vehicle count')
    o=4;maps=[]
    for _ in range(num):
        count=struct.unpack_from('<I',data,o)[0];o+=4
        end=o+count*9
        if end>len(data):raise ValueError('invalid penalty section length')
        vals={}
        for fid,point,kind in struct.iter_unpack('<IIB',data[o:end]):
            if kind not in TYPES or (fid,point) in vals:raise ValueError('invalid/duplicate stored penalty')
            vals[fid,point]=kind
        maps.append(vals);o=end
    if o!=len(data):raise ValueError('unexpected trailing section bytes')
    return maps[2],dict(offset=pos,size=size,vehicle_counts=[len(m) for m in maps])
def analyze(run,maps_dir):
    rows=list(csv.DictReader(open(run/'interval_analysis.tsv'),delimiter='\t'))
    regs={r['region'] for r in rows}
    maps={r:read_car(maps_dir/(r+'.mwm')) for r in regs}
    out=[];previous=None
    for r in rows:
        info=dict(route=r['route'],ordinal=r['ordinal'],feature=r['feature'],segment=r['segment'],forward=r['forward'])
        if previous and int(previous['ordinal'])+1==int(r['ordinal']) and previous['region']==r['region'] and previous['route']==r['route']:
            pt=int(previous['segment'])+int(previous['forward'])
            key=(int(previous['feature']),pt)
            kind=maps[r['region']][0].get(key,0);label,seconds=TYPES[kind]
            info.update(previous_feature=key[0],previous_front_point=key[1],stored_type=label,stored_seconds=seconds)
            if r['remaining_seconds']:
                remaining=float(r['remaining_seconds'])
                uturn=(previous['feature']==r['feature'] and previous['segment']==r['segment'] and previous['forward']!=r['forward'])
                if remaining+1e-4>=seconds:
                    info.update(remaining_seconds=remaining,after_node=remaining-seconds,uturn_geometry=uturn,
                                same_feature=(previous['feature']==r['feature']))
                else:info['warning']='stored penalty > measured residual; fake/partial or unmatched context'
        out.append(info);previous=r
    return dict(section_info={r:m[1] for r,m in maps.items()},records=out)
if __name__=='__main__':
    p=pathlib.Path(sys.argv[1]);d=analyze(p,pathlib.Path(sys.argv[2]));(p/'F19K_saved_roadpoint_penalties.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
    rows=d['records'];print('sections',d['section_info'])
    for r in rows:
        if r.get('stored_seconds') or abs(r.get('after_node',0))>.0001:print(r)
    print('sum stored applied-candidate seconds',sum(r.get('stored_seconds',0) for r in rows if 'after_node'in r),
          'sum residual after stored',sum(r.get('after_node',0) for r in rows),'warnings',[r for r in rows if 'warning'in r])
