"""Offline candidate adapter; no API calls."""
import math
from track_probe import prepare, summarize

def candidates(routes):
    if not 1 <= len(routes) <= 4: raise ValueError('candidate count')
    seen=set(); out=[]
    for item in routes:
        mode=item['mode']
        if mode not in ('free','general1','general2','paid') or mode in seen: raise ValueError('mode')
        seen.add(mode)
        out.append({'mode':mode,'manual_only':mode=='paid','request':prepare(item['valhalla'])})
    return out

def distance(a,b):
    x,y=map(math.radians,(a['latitude'],b['latitude'])); d=y-x
    l=math.radians(b['longitude']-a['longitude'])
    return 12742000*math.asin(min(1,math.sqrt(math.sin(d/2)**2+math.cos(x)*math.cos(y)*math.sin(l/2)**2)))

def assess(candidate,response):
    result=summarize(response); route=response['routes'][0]
    original=candidate['request']['body']['supportingPoints']
    actual=[p for leg in route.get('legs',[]) for p in leg.get('points',[])]
    def ordered(a,b):
        j=0
        for p in a:
            while j<len(b) and distance(p,b[j])>50: j+=1
            if j==len(b): return False
        return True
    result['geometry_proximity_pass']=bool(actual and distance(original[0],actual[0])<=50 and distance(original[-1],actual[-1])<=50 and ordered(original,actual) and ordered(actual,original))
    result['restrictions']=[{'type':s.get('sectionType'),'start':s.get('startPointIndex'),'end':s.get('endPointIndex'),'details':s.get('simpleCategory'),'magnitude':s.get('magnitudeOfDelay')} for s in route.get('sections',[]) if s.get('sectionType') in ('TRAFFIC','ROAD_CLOSURE','RESTRICTED','TOLL','TOLL_ROAD')]
    result['restriction_clearance_verified']=False
    result['free_highway_verified']=False
    result['product_acceptance']=False
    return result
