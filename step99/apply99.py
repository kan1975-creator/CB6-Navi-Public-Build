from pathlib import Path
import sys
p=Path(sys.argv[1])
a=p/'MwmActivity.java'
s=a.read_text()
def replace(x,y):
    global s
    if s.count(x)!=1:raise ValueError('activity anchor: '+x)
    s=s.replace(x,y)
replace('  long cb6RouteGeneration()', '''  private Cb6Status99 cb6Status99;
  private long cb6TrafficEpoch99;
  private static final ThreadLocal<Long> cb6Lease99=new ThreadLocal<>();
  static void cb6Snapshot99(long expires){cb6Lease99.set(expires);}
  long cb6RouteGeneration()''')
replace('    super.onStart();','''    super.onStart();
    if(cb6Status99==null)cb6Status99=new Cb6Status99(this,this::cb6RouteGeneration);
    cb6Status99.start();''')
replace('    super.onStop();','''    ++cb6TrafficEpoch99;
    if(cb6Status99!=null)cb6Status99.stop();
    super.onStop();''')
replace('    mCb6RequestedGeneration = generation;', '''    mCb6RequestedGeneration = generation;
    final long epoch99=++cb6TrafficEpoch99;
    if(cb6Status99!=null)cb6Status99.reset();''')
replace('java.util.List<Cb6ValhallaChoices.Route> routes = Cb6Engine.route(dir,a,b,c,d);','''java.util.List<Cb6ValhallaChoices.Route> routes;
        final Long lease99;
        cb6Lease99.remove();
        try {
          routes=Cb6Engine.route(dir,a,b,c,d);
          lease99=cb6Lease99.get();
        } finally {cb6Lease99.remove();}
        MwmActivity ui99=owner.get();
        if(ui99!=null && lease99!=null && routes!=null){
          for(Cb6ValhallaChoices.Route candidate99:routes){
            if(candidate99.role!=3)continue;
            final double seconds99=candidate99.seconds;
            ui99.runOnUiThread(()->{
              MwmActivity target99=owner.get();
              if(target99!=null && target99.cb6Status99!=null &&
                 target99.cb6TrafficEpoch99==epoch99 && !target99.isFinishing() && !target99.isDestroyed())
                target99.cb6Status99.bound(generation,lease99,seconds99);
            });
            break;
          }
        }''')
engine=p/'Cb6Engine.java'
e=engine.read_text()
anchor='final Cb6TrafficArchive.Snapshot traffic=selected;'
if e.count(anchor)!=1:raise ValueError('expected Step87H traffic selection')
e=e.replace(anchor,anchor+'\n    MwmActivity.cb6Snapshot99(traffic==null?0L:traffic.expires);')
label=p/'Cb6TrafficLabel98.java'
t=label.read_text()
guard='state.foregroundOnline()&&state.displayLicensed()&&state.freemiumVerified()'
if t.count(guard)!=1:raise ValueError('display anchor')
t=t.replace(guard,'state instanceof Cb6Status99 ? state.foregroundOnline() : ('+guard+')')
a.write_text(s)
engine.write_text(e)
label.write_text(t)
