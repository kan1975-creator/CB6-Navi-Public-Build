from pathlib import Path
import sys
root=Path(sys.argv[1]); here=Path(__file__).parent
p=root/'android/app/src/main/java/app/organicmaps/MwmActivity.java'
s=p.read_text()
def replace(a,b):
 global s
 if s.count(a)!=1: raise RuntimeError('anchor mismatch: '+a)
 s=s.replace(a,b,1)
replace('  private MapController mMapController;', '  private MapController mMapController;\n  private app.organicmaps.cb6.jartic.JarticOverlay jarticOverlay;')
replace('    getLifecycle().addObserver(mMapController);','''    getLifecycle().addObserver(mMapController);
    android.view.View jarticMap = findViewById(R.id.map);
    android.widget.RelativeLayout jarticParent = findViewById(R.id.map_container);
    if (jarticMap.getParent() != jarticParent) throw new IllegalStateException("JARTIC map host mismatch");
    jarticOverlay = new app.organicmaps.cb6.jartic.JarticOverlay(jarticParent, jarticMap);
    getLifecycle().addObserver(new androidx.lifecycle.DefaultLifecycleObserver() {
      @Override public void onDestroy(androidx.lifecycle.LifecycleOwner owner) { jarticOverlay.close(); }
    });''')
replace('    super.onResume();','    super.onResume();\n    if (jarticOverlay != null) jarticOverlay.resume();')
replace('    super.onPause();','    if (jarticOverlay != null) jarticOverlay.pause();\n    super.onPause();')
dest=p.parent/'cb6/jartic/JarticOverlay.java';dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes((here/'JarticOverlay.java').read_bytes());p.write_text(s)
