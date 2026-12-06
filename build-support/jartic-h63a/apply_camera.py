from pathlib import Path
import sys
root = Path(sys.argv[1]); here = Path(__file__).parent
cpp = root/'android/sdk/src/main/cpp/app/organicmaps/sdk/Framework.cpp'
java = root/'android/sdk/src/main/java/app/organicmaps/sdk/Framework.java'
a = 'JNIEXPORT jdoubleArray JNICALL Java_app_organicmaps_sdk_Framework_nativeGetScreenRectCenter'
b = '  public static native double[] nativeGetScreenRectCenter();'
s, t = cpp.read_text(), java.read_text()
assert s.count(a)==1 and t.count(b)==1
assert 'nativeCb6JarticCamera' not in s+t
s = '#include "drape_frontend/visual_params.hpp"\n#include <cmath>\n' + s
cpp.write_text(s.replace(a,(here/'camera.inc').read_text()+'\n'+a,1))
java.write_text(t.replace(b,b+'\n  public static native double[] nativeCb6JarticCamera(int width, int height);',1))
