# Read-only graph audit. Field offsets and recovery predicates follow Valhalla
# 266e7d5da baldr/{graphtileheader,nodeinfo,directededge}.h and shortcut_recovery.h.
import base64, hashlib, io, json, struct, zipfile
from pathlib import Path
from collections import Counter
from types import SimpleNamespace as NS

def sha(data):
    return hashlib.sha256(data).hexdigest()

def check(test, msg):
    if not test:
        raise ValueError(msg)

pins = [["tiles/0/002/960.gph","423e6c32852c8e00262c1aa55736c046850bb3e8a45bb710c2968262b2a46f4e","7f36bb59f8a810679db196a02a71ba8dbf9667e08aaaf8857056386d13c19123"],["tiles/0/003/049.gph","03ab3cea665346bf9d651c334bc46f76f6dee42e6d22e34308201e39fce0afe9","5cb0c814d86a056f80ea5cb6aa6cce85e5058ebea3e96c54e411d0bfa68fbb3a"],["tiles/0/003/050.gph","951da5e43cc61b7a1282da6f9869cfff7c2e6d8b0b93f1cdac3c80daa1462d60","46e3926272f5bead570bf0d4845c95a990f8f56961541291ee6e3dbc7d38083e"],["tiles/0/003/051.gph","5d7e726bd7719cc4a97c34b883db44c17c0a44c6620e786766e37f1aae08e166","9f3d1338db8d710bcedf12948d17191e5e8c0ad3fdc00cb3484bf0172f100ec4"]]
runtime = zipfile.ZipFile('transfer.zip').read('runtime.zip')
check(sha(runtime)=='22d8ac2b4e4800f91540165645befe25e18c07a52452f7a21af62d4c89c63c05','runtime')
z = zipfile.ZipFile(io.BytesIO(runtime))
tiles = {}
mask = (1<<25)-1
for name in z.namelist():
    if not name.endswith('.gph'):
        continue
    b = z.read(name)
    tid = struct.unpack_from('<Q',b)[0]&mask
    if tid&7:
        continue
    n = struct.unpack_from('<Q',b,40)[0]
    nodes,edges = n&2097151,(n>>21)&2097151
    start = 272+32*nodes+8*(struct.unpack_from('<I',b,48)[0]&4194303)
    check(tid not in tiles and start+48*edges<=len(b),'layout')
    tiles[tid] = NS(b=b,start=start,nodes=nodes,edges=edges)

def node(g):
    t = tiles[g&mask]
    idx = g>>25
    check(idx<t.nodes,'node bounds')
    x = struct.unpack_from('<Q',t.b,280+32*idx)[0]
    return x&2097151,(x>>21)&127,(x>>57)&15

def edge(tid,i):
    t = tiles[tid]
    check(i<t.edges,'edge bounds')
    x,y,v,a,l,f = struct.unpack_from('<6Q',t.b,t.start+i*48)
    return NS(id=tid+(i<<25),end=x&((1<<46)-1),speed=v&255,cls=v>>54&7,
              auto=a&1,length=l>>32&16777215,sc=f>>46&127,sup=f>>53&127,
              shortcut=f>>60&1,use=v>>40&63,link=f>>63,
              key=(y>>62&1,v>>40&63,v>>54&255,a&16777215,a>>47&1,a>>60&1,f>>63))

def outgoing(g):
    first,count,_ = node(g)
    return [edge(g&mask,i) for i in range(first,first+count)]

targets = {}
payload = bytearray()
for name,old,new in pins:
    tid = int(name[8:-4].replace('/',''))<<3
    t=tiles[tid]
    pairs=bytearray()
    for i in range(t.edges):
        e=edge(tid,i)
        if e.cls!=2 or e.speed!=75 or not e.auto or e.shortcut or e.link:
            continue
        density=node(e.end)[2]
        speed=56 if density<=5 else 42 if density<=10 else 34
        pairs.extend(struct.pack('<IB',t.start+48*i+16,speed))
        targets[e.id]=speed
    print(name,len(pairs)//5,flush=True)
    payload.extend(('\t'.join([name,old,new,base64.b64encode(pairs).decode()])+'\n').encode())
check(sha(payload)=='effb41edfb54fb35953328f59cd7bcefaab7b9d2805a08968770932f1d7c4e5d','Step95 payload')
check(Counter(targets.values())=={56:26248,42:2005},'speed distribution')
def recover(g,start,shortcut):
    path=[start]
    length=start.length
    prev=g
    while path[-1].end!=shortcut.end:
        at=path[-1].end
        choices=[x for x in outgoing(at) if x.end!=prev and not x.shortcut
                 and x.key==shortcut.key and x.use!=43]
        check(choices,'no continuation')
        nxt=choices[0]
        check(all(x.id!=nxt.id for x in path),'cycle')
        path.append(nxt)
        length+=nxt.length
        check(length<=shortcut.length+(len(path)+1)//2+1,'too long')
        prev=at
    check(abs(length-shortcut.length)<=1+(len(path)+1)//2,'length')
    return path

import os,subprocess,tarfile,math
W=Path('work').resolve()
W.mkdir(exist_ok=False)
z.extractall(W)
G=W/'cb6-vh-50466133612'
origin={t:bytearray(v.b) for t,v in tiles.items()}
def set_speed(eid,speed):
    tid=eid&mask
    origin[tid][tiles[tid].start+48*(eid>>25)+16]=speed
def save_tiles():
    for tid,data in origin.items():
        index=f'{tid>>3:06d}'
        path=G/'tiles'/'0'/index[:3]/(index[3:]+'.gph')
        if data!=tiles[tid].b:path.write_bytes(data)
for eid,speed in targets.items():set_speed(eid,speed)
save_tiles()
# Correct the shortcut's original time by only the change in constituent traversal time.
# Select the better adjacent integral speed in time space. Never alter access or toll bits.
rows=[];skipped=0
for tid,t in tiles.items():
    for j in range(t.nodes):
        g=tid+(j<<25)
        out=outgoing(g)
        for sc in out:
            if not sc.shortcut or sc.cls!=2 or not sc.auto:continue
            start=next((x for x in out if x.sup&sc.sc),None)
            if not start:skipped+=1;continue
            try:path=recover(g,start,sc)
            except (ValueError,KeyError):skipped+=1;continue
            if not any(x.id in targets for x in path):continue
            check(sc.speed and sc.length,'shortcut speed')
            delta=sum(3.6*x.length*(1/targets[x.id]-1/x.speed) for x in path if x.id in targets)
            desired=3.6*sc.length/sc.speed+delta
            ideal=3.6*sc.length/desired
            speed=min([max(1,math.floor(ideal)),math.ceil(ideal)],key=lambda v:abs(3.6*sc.length/v-desired))
            error=abs(3.6*sc.length/speed-desired)
            check(error<=delta+1e-7 and speed<=sc.speed,'regression')
            set_speed(sc.id,speed)
            rows.append((sc.id,speed,delta,error,start.id in targets))
print('CORRECTION',len(rows),sum(x[4] for x in rows),skipped,round(sum(x[2] for x in rows),3),round(sum(x[3] for x in rows),3),flush=True)
check(sum(x[4] for x in rows)==941,'missing previously identified starts')
save_tiles()
check(sha(json.dumps(sorted(rows)).encode())=='1d42d85aa5f6b6c1e1d7769111a6dcad34a019e3e76643c0379a24ee39f4204a','candidate pin')
print("Isolated comparison only. Do not publish the modified graph or replace the live cache.")
