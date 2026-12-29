"""Step96, run only in disposable Step94 emulator. Inputs stay on runner."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json, gzip, struct, re, base64, subprocess, sys
import frida

def digest(data):
    return sha256(data).hexdigest()

def overlay(root, patch):
    source = patch.read_text().split('String.join("",',1)[1].split(');',1)[0]
    raw = gzip.decompress(base64.b64decode(''.join(re.findall(r'"([A-Za-z0-9+/=]+)"',source)),validate=True))
    if digest(raw) != 'effb41edfb54fb35953328f59cd7bcefaab7b9d2805a08968770932f1d7c4e5d':
        raise ValueError('unexpected overlay')
    names=set()
    counts=Counter()
    for row in raw.decode('ascii').splitlines():
        name,old,new,pairs=row.split('\t')
        if name in names or not re.fullmatch(r'tiles/0/(?:\d{3}/)+\d{3}\.gph',name):
            raise ValueError('tile name')
        names.add(name)
        matches=[f for f in root.rglob(name.split('/',1)[1]) if digest(f.read_bytes())==old]
        if len(matches)!=1:
            raise ValueError('primary tile not uniquely identified')
        path=matches[0]
        data=bytearray(path.read_bytes())
        prev=-1
        for offset,speed in struct.iter_unpack('<IB',base64.b64decode(pairs,validate=True)):
            if offset<=prev or data[offset]!=75 or speed not in (56,42):
                raise ValueError('wrong speed change')
            data[offset]=speed
            counts[speed]+=1
            prev=offset
        if digest(data)!=new:
            raise ValueError('candidate hash')
        path.write_bytes(data)
    if len(names)!=4 or counts!={56:26248,42:2005}:
        raise ValueError('coverage')

def adb(*args):
    return subprocess.check_output(['adb',*args],timeout=240).decode().strip()

def main(pid):
    code=Path('measure.js').read_text()
    device=frida.get_usb_device(timeout=20)
    session=device.attach(pid)
    try:
        script=session.create_script(code)
        script.load()
        measure=script.exports_sync.measure
        before=measure(False,None)
        if not before['ordinary']:
            raise ValueError('baseline role 3 absent')
        cache=before['path']
        if not re.fullmatch(r'/data/(?:user/0|data)/jp\.cb6\.navi/[\w./-]+',cache) or '..' in cache:
            raise ValueError('unexpected cache')
        root=Path('copy96')
        if root.exists():
            raise ValueError('stale copy')
        adb('pull',cache,str(root))
        overlay(root,Path('input.patch'))
        target='/data/user/0/jp.cb6.navi/files/step96-copy'
        owner=adb('shell','stat','-c','%u:%g',cache)
        if not re.fullmatch(r'\d+:\d+',owner):
            raise ValueError('cache ownership')
        adb('shell','test','!','-e',target)
        adb('push',str(root),target)
        adb('shell','chown','-R',owner,target)
        adb('shell','restorecon','-R',target)
        after=measure(True,before['ordinary']['shape'])
        if after['fixed']['ids']!=before['chosen']['ids']:
            raise ValueError('fixed path changed')
        def summary(m):
            if not m['ordinary']:
                return {'status':'ROLE_3_ABSENT'}
            ids=m['chosen']['ids']
            return dict(seconds=m['ordinary']['seconds'],metres=m['ordinary']['metres'],
                        walk_s=m['chosen']['seconds'],edge_count=len(ids),
                        ids_sha256=digest(json.dumps(ids).encode()))
        result=dict(reference='Step94 emulator only',before=summary(before),after=summary(after),
                    fixed_after_s=after['fixed']['seconds'],hierarchy='NOT_MEASURED')
        Path('evidence/result.json').write_text(json.dumps(result,indent=2))
        print(json.dumps(result))
        if not after['ordinary']:
            raise ValueError('candidate role 3 absent')
    finally:
        session.detach()

if __name__=='__main__':
    main(int(sys.argv[1]))
