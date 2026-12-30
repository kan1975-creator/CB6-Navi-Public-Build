"""Offline request preparation and response validation; no network operations."""
import json, math, argparse
from pathlib import Path

def decode(shape):
    i=0; lat=lon=0; points=[]
    while i<len(shape):
        vals=[]
        for _ in range(2):
            n=shift=0
            while True:
                if i>=len(shape) or shift>35: raise ValueError('invalid polyline')
                b=ord(shape[i])-63; i+=1
                if not 0<=b<=63: raise ValueError('invalid character')
                n|=(b&31)<<shift; shift+=5
                if b<32: break
            vals.append(~(n>>1) if n&1 else n>>1)
        lat+=vals[0]; lon+=vals[1]
        if abs(lat)>90000000 or abs(lon)>180000000: raise ValueError('coordinate range')
        points.append({'latitude':lat/1e6,'longitude':lon/1e6})
    return points

def prepare(valhalla):
    trip=valhalla['trip']; points=[]
    for leg in trip['legs']:
        p=decode(leg['shape'])
        points.extend(p[1:] if points and p and points[-1]==p[0] else p)
    if len(points)<2: raise ValueError('missing route geometry')
    return {'method':'POST','query':{'reconstructionMode':'track','traffic':'live','travelMode':'car','maxAlternatives':0,'sectionType':'traffic'},'body':{'supportingPoints':points},'endpoints':[points[0],points[-1]]}

def summarize(response):
    routes=response.get('routes',[])
    if len(routes)!=1: raise ValueError('expected one reconstructed route')
    r=routes[0]; s=r['summary']; out={}
    for k in ('lengthInMeters','travelTimeInSeconds','trafficDelayInSeconds'):
        v=s[k]
        if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v<0: raise ValueError(k)
        out[k]=v
    out['sections']=len(r.get('sections',[])); out['route_preservation_verified']=False
    return out

def main():
    p=argparse.ArgumentParser(); p.add_argument('valhalla',type=Path); p.add_argument('--response',type=Path); a=p.parse_args()
    result=prepare(json.loads(a.valhalla.read_text()))
    if a.response: result['response_summary']=summarize(json.loads(a.response.read_text()))
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
