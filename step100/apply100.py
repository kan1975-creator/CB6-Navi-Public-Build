"""Use in a disposable Step93A Java tree after Step99 UI overlay; not a release build."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
j=root/'android/app/src/main/java/app/organicmaps'
ctrl=root/'android/sdk/src/main/java/app/organicmaps/sdk/routing/RoutingController.java'
changes={}
def edit(name,old,new):
    p=j/name if isinstance(name,str) else name
    s=changes[p] if p in changes else p.read_text()
    if s.count(old)!=1: raise ValueError(str(p)+': '+old[:72])
    changes[p]=s.replace(old,new)
edit('MwmActivity.java','private Cb6Status99 cb6Status99;', '''private Cb6Status99 cb6Status99;
  private final Cb6Auto100 cb6Auto100=new Cb6Auto100();''')
edit('MwmActivity.java','cb6Status99.start();','cb6Status99.start();\n    Cb6Auto100.EVENTS.attach(cb6Auto100);')
edit('MwmActivity.java','++cb6TrafficEpoch99;\n    if(cb6Status99!=null)cb6Status99.stop();','Cb6Auto100.EVENTS.detach(cb6Auto100);\n    ++cb6TrafficEpoch99;\n    if(cb6Status99!=null)cb6Status99.stop();')
edit(ctrl,'  private void cb6ReplanFromCurrentPosition()',"""  public boolean cb6TrafficReplan100(long version)
  {
    if (!isNavigating() || !isVehicleRouterType() ||
        version != Framework.nativeCb6SelectionVersion() ||
        Framework.nativeCb6DirectPending()) return false;
    final MapObject to = getEndPoint();
    final MapObject from = mCb6LocationHelper == null ? null : mCb6LocationHelper.getMyPosition();
    if (from == null || to == null || MapObject.same(from, to)) return false;
    cb6ReplanFromCurrentPosition();
    return true;
  }

  private void cb6ReplanFromCurrentPosition()""")
edit('Cb6Runtime.java','''return Cb6TrafficArchive.publishSynthetic(original,corrected,seed,input,
          digest,issued,expires,System.currentTimeMillis()/1000);''','''Cb6TrafficArchive.Snapshot fresh100=Cb6TrafficArchive.publishSynthetic(original,corrected,seed,input,
          digest,issued,expires,System.currentTimeMillis()/1000);
      if(fresh100!=null)Cb6Auto100.EVENTS.published(fresh100.sha256,fresh100.expires);
      return fresh100;''')
edit('Cb6EtaCache.java','cb6-eta60-fare84-tz87-50466133612-v3','cb6-eta60-fare84-tz87-view100-50466133612-v5')
edit('Cb6EtaCache.java','verifyCache(stage,source);','Cb6Hierarchy100.stage(stage,source.keySet());\n        verifyCache(stage,source);')
edit('Cb6EtaCache.java','verifyOne(cache.resolve("seed"),source,SEED);','verifyOne(cache.resolve("seed"),source,SEED);\n    Cb6Hierarchy100.verify(cache,source.keySet());')
edit('Cb6EtaCache.java','new Path[]{cache,cache.resolve("seed")}','new Path[]{cache,cache.resolve("seed"),cache.resolve("view100")}')
edit('Cb6EtaCache.java','paths.add(root.resolve("SHA256SUMS"));','paths.add(root.resolve(root.equals(cache.resolve("view100"))?"SHA256SUMS.base":"SHA256SUMS"));')
edit('Cb6Engine.java','Cb6EtaCache.config(dir,corrected,traffic)','Cb6EtaCache.config(dir,new File(corrected,"view100"),traffic)')
edit('Cb6TrafficArchive.java','"cb6-traffic-"+GRAPH+"-tz87"','"cb6-traffic-"+GRAPH+"-tz87-view100"')
for path,data in changes.items():path.write_text(data)
print("STEP100 overlays",len(changes))
