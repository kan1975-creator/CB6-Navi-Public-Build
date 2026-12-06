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

h = root/'libs/map/framework.hpp'
f = root/'libs/map/framework.cpp'
u, v = h.read_text(), f.read_text()
def once(s,a,b):
    assert s.count(a)==1, a
    return s.replace(a,b,1)
u=once(u,'  TViewportChangedFn m_viewportChangedFn;', '  TViewportChangedFn m_viewportChangedFn;\n  TViewportChangedFn m_cb6JarticListener;')
u=once(u,'  void SetViewportListener(TViewportChangedFn const & fn);','  void SetViewportListener(TViewportChangedFn const & fn);\n  void SetCb6JarticListener(TViewportChangedFn const & fn) { m_cb6JarticListener = fn; }')
v = '#include <atomic>\n#include <memory>\n' + v
v=once(v,'SetModelViewListener([this](ScreenBase const & screen)','SetModelViewListener([this, generation = std::make_shared<std::atomic<unsigned long long>>(0)](ScreenBase const & screen)')
v=once(v,'{ GetPlatform().RunTask(Platform::Thread::Gui, [this, screen]() { OnViewportChanged(screen); }); });','{ auto const ticket = generation->fetch_add(1, std::memory_order_relaxed) + 1; GetPlatform().RunTask(Platform::Thread::Gui, [this, screen, generation, ticket]() { OnViewportChanged(screen); if (m_cb6JarticListener && generation->load(std::memory_order_relaxed) == ticket) m_cb6JarticListener(screen); }); });')
h.write_text(u); f.write_text(v)
java.write_text(once(java.read_text(), '  public static native double[] nativeCb6JarticCamera(int width, int height);', '  public static native double[] nativeCb6JarticCamera(int width, int height);\n  public interface Cb6JarticCameraListener { @androidx.annotation.Keep void onCamera(double[] values); }\n  public static native void nativeCb6JarticListener(Cb6JarticCameraListener listener, int width, int height);'))
