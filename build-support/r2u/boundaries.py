"""Prepare the OSM endpoint inventory and whole-way operator-boundary witnesses.

Inputs are GeoJSONSeq OGR exports of motorway/motorway_link lines and
motorway_junction points from signal_v3_261001_roads.osm.pbf (OpenStreetMap,
ODbL). OGR fields: osm_id, highway, oneway, name, ref, toll. Coordinates use
the original seven decimal places. This preparation never reads an MWM.
"""
import csv
import heapq
import json
import math
import sys
from collections import defaultdict

gov = "https://www.hkd.mlit.go.jp/"
nexco = "https://www.driveplaza.com/traffic/tolls_etc/e_tolls/pdf/hokkaido_all_distance.pdf"
rules = [
    ("free", "音中道路", "音威子府IC 中川IC", gov+"as/release/pm5osg0000000mto-att/fvme8k0000000zwo.pdf"),
    ("free", "茂辺地木古内道路", "北斗茂辺地IC 木古内IC", gov+"hk/release/v151sd0000000v9z-att/v151sd00000047rp.pdf"),
    ("free", "空港道路", "函館JCT/IC 赤川IC 函館空港IC", gov+"hk/release/mt6nfj000000dn1x-att/v151sd0000000iyt.pdf"),
    ("free", "道東自動車道", "本別IC 浦幌IC 白糠IC 庶路IC 阿寒IC 釧路空港IC 釧路西IC 釧路中央IC 釧路東IC 釧路別保IC", "https://www.kushiro.pref.hokkaido.lg.jp/ts/tss/doutoudou/access.html"),
    ("paid", "道東自動車道", "千歳恵庭JCT 千歳東IC 追分町IC 夕張IC むかわ穂別IC 占冠IC トマムIC 十勝清水IC 芽室IC 帯広JCT 音更帯広IC 池田IC 本別JCT 本別IC", "https://www.e-nexco.co.jp/special/hokkaido4lane/map/index.html"),
    ("paid", "道東自動車道", "本別JCT 足寄IC", "https://www.e-nexco.co.jp/special/hokkaido4lane/map/index.html"),
    ("paid", "道央自動車道", "大沼公園IC 森IC 落部IC 八雲IC 国縫IC 長万部IC 黒松内JCT 豊浦IC 虻田洞爺湖IC 伊達IC 室蘭IC 登別室蘭IC 登別東IC 白老IC 苫小牧西IC 苫小牧東IC 新千歳空港IC 千歳IC 千歳恵庭JCT 恵庭IC 北広島IC 札幌南IC 札幌JCT 江別西IC 江別東IC 岩見沢IC 三笠IC 美唄IC 奈井江砂川IC 滝川IC 深川JCT 深川IC 旭川鷹栖IC 旭川北IC 比布JCT 和寒IC 士別剣淵IC", nexco),
    ("paid", "札樽自動車道", "札幌JCT 札幌北IC 札幌西IC 手稲IC 銭函IC 朝里IC 小樽IC", nexco),
    ("paid", "後志自動車道", "余市IC 小樽塩谷IC 小樽JCT", nexco),
    # The development bureau defines the complete former Kushiro Outer Ring
    # as Kushiro-nishi to Kushiro-beppo. The prefecture confirms its tariff.
    ("free", "釧路外環状道路", "釧路西IC 釧路別保IC", "https://www.kushiro.pref.hokkaido.lg.jp/ts/tss/doutoudou/access.html"),
]

def point(pair):
    return tuple(round(n*1e7) for n in pair)

def encode(p):
    return ",".join(map(str,p))

def load(path):
    for line in open(path):
        item = json.loads(line)
        yield item["properties"], item["geometry"]["coordinates"]

def main():
    ways = {int(p["osm_id"]):(p,list(map(point,coords))) for p,coords in load(sys.argv[1])}
    places = defaultdict(set)
    for p,coords in load(sys.argv[2]):
        places[p.get("name","")].add(point(coords))
    evidence = defaultdict(set)
    for rule,(status,route,stations,url) in enumerate(rules):
        graph = defaultdict(list)
        for wid,(p,coords) in ways.items():
            if p["highway"] != "motorway" or route not in p.get("name",""):
                continue
            for i,(a,b) in enumerate(zip(coords,coords[1:])):
                weight = math.hypot((a[0]-b[0])*0.73,a[1]-b[1])
                graph[a].append((b,weight,wid,i,1))
                if p.get("oneway") == "no":
                    graph[b].append((a,weight,wid,i,0))
        stops = [(s,places[s]&graph.keys()) for s in stations.split()]
        stops = [(s,pts) for s,pts in stops if pts]
        # These operator notices cover the entire named construction
        # project. Keep only mainline components touching an official terminal.
        if rule in (0,1,2,9):
            undirected = defaultdict(set)
            for a,edges in graph.items():
                for b,*_ in edges:
                    undirected[a].add(b)
                    undirected[b].add(a)
            reached = set().union(*(places[s] for s in (stations.split()[0],stations.split()[-1])))
            stack = list(reached)
            while stack:
                new = undirected[stack.pop()] - reached
                reached.update(new)
                stack.extend(new)
            for w,(p,coords) in ways.items():
                if p['highway']=='motorway' and route in p.get('name','') and all(a in reached for a in coords):
                    evidence[w,1].add(rule)
                    if p.get('oneway') == 'no':
                        evidence[w,0].add(rule)
        coverage = defaultdict(set)
        for (s,aa),(t,bb) in zip(stops,stops[1:]):
            for src,dst in ((aa,bb),(bb,aa)):
                for a in src:
                    costs = {a:0}
                    prev = {}
                    queue = [(0,a)]
                    while queue:
                        cost,u = heapq.heappop(queue)
                        if cost != costs[u]:
                            continue
                        for v,length,w,i,f in graph[u]:
                            new = cost+length
                            if new < costs.get(v,float("inf")):
                                prev[v] = (u,w,i,f)
                                costs[v] = new
                                heapq.heappush(queue,(new,v))
                    for b in dst:
                        if b not in prev or costs[b] > 2.7*math.hypot((a[0]-b[0])*.73,a[1]-b[1]):
                            continue
                        u = b
                        while u != a:
                            u,w,i,f = prev[u]
                            coverage[w,f].add(i)
        for (w,f),segments in coverage.items():
            if len(segments) == len(ways[w][1])-1:
                evidence[w,f].add(rule)
    with open("ways.tsv","w") as out:
        writer = csv.writer(out,delimiter="\t",lineterminator="\n")
        for w,(p,xy) in sorted(ways.items()):
            writer.writerow([w,1 if p['highway']=='motorway' else 2,p.get('oneway',''),p.get('toll',''),p.get('name',''),p.get('ref',''),len(xy)-1,
                             encode(xy[0]),encode(xy[-1]),encode(xy[1]),encode(xy[-2]),
                             ','.join(map(str,sorted(evidence[w,1]))),','.join(map(str,sorted(evidence[w,0]))),';'.join(encode(c) for c in xy)])
    with open("junctions.tsv","w") as out:
        for name,points in sorted(places.items()):
            for p in sorted(points):
                if name:
                    print(encode(p),name,sep="\t",file=out)

if __name__ == "__main__":
    main()
