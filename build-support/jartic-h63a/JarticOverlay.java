package app.organicmaps.cb6.jartic;

import android.content.Context;
import android.graphics.Color;
import android.graphics.RectF;
import android.net.Uri;
import android.util.AtomicFile;
import android.util.Log;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.widget.RelativeLayout;
import app.organicmaps.sdk.Framework;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import org.maplibre.android.MapLibre;
import org.maplibre.android.maps.*;
import org.maplibre.android.camera.CameraPosition;
import org.maplibre.android.camera.CameraUpdateFactory;
import org.maplibre.android.geometry.LatLng;
import org.maplibre.android.style.layers.Layer;
import org.maplibre.android.style.layers.PropertyFactory;

public final class JarticOverlay implements AutoCloseable {
  private static final String TAG = "CB6-JARTIC";
  private static final ExecutorService FILE_IO = Executors.newSingleThreadExecutor();
  private final View surface;
  private final MapView view;
  private MapLibreMap map;
  private double[] last, latest;
  private final View.OnLayoutChangeListener layoutListener = (v,l,t,r,b,ol,ot,or_,ob) -> {
    if (running && (r-l != or_-ol || b-t != ob-ot)) registerCamera();
  };
  private boolean ready, running, closed, reported, layersVisible;
  private Style activeStyle;

  public JarticOverlay(RelativeLayout parent, View surface) {
    this.surface = surface;
    Context context = parent.getContext();
    MapLibre.getInstance(context);
    MapLibreMapOptions options = MapLibreMapOptions.createFromAttributes(context)
        .textureMode(true).translucentTextureSurface(true).foregroundLoadColor(Color.TRANSPARENT)
        .logoEnabled(false).attributionEnabled(false).compassEnabled(false);
    view = new MapView(context, options) {
      @Override public boolean dispatchTouchEvent(MotionEvent event) { return false; }
    };
    view.setFocusable(false);
    view.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS);
    view.onCreate(null);
    parent.addView(view, parent.indexOfChild(surface) + 1, new RelativeLayout.LayoutParams(-1,-1));
    Log.i(TAG, "overlay attached");
    view.addOnDidFinishRenderingFrameListener((fully, encoding, rendering) -> {
      if (reported || !fully || !ready || !running || !layersVisible) return;
      RectF bounds = new RectF(0, 0, view.getWidth(), view.getHeight());
      java.util.List<org.maplibre.geojson.Feature> features = map.queryRenderedFeatures(bounds, "signal-icon");
      int count = features.size();
      if (count > 0) {
        reported = true;
        Log.i(TAG, "SIGNAL_RENDERED count=" + count + " camera=" + map.getCameraPosition()
            + " first=" + features.get(0).toJson());
      }
    });
    FILE_IO.execute(() -> {
      try {
        String json = loadStyle(context.getApplicationContext());
        view.post(() -> {
          if (closed) return;
          view.getMapAsync(m -> {
            if (closed) return;
            map = m;
            m.setStyle(new Style.Builder().fromJson(json), style -> {
              if (closed) return;
              activeStyle = style;
              ready = true;
              Log.i(TAG, "MAPLIBRE_READY");
              if (running) { if (latest != null) sample(latest); else sampleInitial(); }
            });
          });
        });
      } catch (IOException e) { Log.e(TAG, "Local PMTiles setup failed", e); }
    });
  }

  private static String loadStyle(Context context) throws IOException {
    String asset = "jartic/regulation.pmtiles";
    long length;
    try (android.content.res.AssetFileDescriptor fd = context.getAssets().openFd(asset)) {
      length = fd.getLength();
    }
    File destination = new File(context.getFilesDir(), "jartic-h62d-regulation.pmtiles");
    AtomicFile local = new AtomicFile(destination);
    if (destination.length() != length) {
      try (InputStream in = context.getAssets().open(asset)) {
        FileOutputStream out = local.startWrite();
        try {
          byte[] buffer = new byte[65536];
          int n;
          long written = 0;
          while ((n = in.read(buffer)) != -1) { out.write(buffer, 0, n); written += n; }
          if (written != length) throw new EOFException(asset);
          local.finishWrite(out);
        } catch (IOException e) { local.failWrite(out); throw e; }
      }
    }
    try (InputStream in = context.getAssets().open("jartic/native-style.json");
         BufferedReader reader = new BufferedReader(new InputStreamReader(in, StandardCharsets.UTF_8))) {
      StringBuilder json = new StringBuilder();
      String line;
      while ((line = reader.readLine()) != null) json.append(line);
      return json.toString().replace("PMTILES_URI", "pmtiles://" + Uri.fromFile(destination));
    }
  }

  private void sampleInitial() {
    if (surface.getWidth() <= 0 || surface.getHeight() <= 0) return;
    onCamera(Framework.nativeCb6JarticCamera(surface.getWidth(), surface.getHeight()));
  }
  private void onCamera(double[] s) {
    if (!running || closed || s == null) return;
    latest = s;
    if (ready) sample(s);
  }
  private void sample(double[] s) {
    if (!ready || surface.getWidth() <= 0 || surface.getHeight() <= 0) return;
    if (s == null || s.length != 6 || Arrays.equals(s, last)) return;
    for (double v : s) if (!Double.isFinite(v)) return;
    double step = Math.hypot(s[2], s[3]) * view.getResources().getDisplayMetrics().density;
    if (step <= 0) return;
    boolean first = last == null;
    last = s;
    // CoMaps selects the next larger ruler label. A 200 m sample yields 500 m.
    boolean visible = s[4] >= 0 && s[4] < 200;
    if (visible != layersVisible) {
      for (Layer layer : activeStyle.getLayers())
        layer.setProperties(PropertyFactory.visibility(visible ? "visible" : "none"));
      layersVisible = visible;
      Log.d(TAG, "signal layers visible=" + visible + " rulerDistance=" + s[4]);
    }
    if (!visible) return;
    map.moveCamera(CameraUpdateFactory.newCameraPosition(new CameraPosition.Builder()
        .target(new LatLng(s[0],s[1])).zoom(Math.log(360 / (512 * step)) / Math.log(2))
        .tilt(Math.min(60.0, s[5])).bearing(-Math.toDegrees(Math.atan2(s[3],s[2]))).build()));
    if (first || !reported) Log.d(TAG, "camera accepted " + Arrays.toString(s));
  }

  private final Framework.Cb6JarticCameraListener cameraListener = this::onCamera;
  private void registerCamera() {
    latest = null; last = null;
    Framework.nativeCb6JarticListener(cameraListener, surface.getWidth(), surface.getHeight());
    sampleInitial();
  }
  public void start() { view.onStart(); }
  public void resume() {
    if (running) return;
    view.onResume(); running = true; surface.addOnLayoutChangeListener(layoutListener); registerCamera();
  }
  public void pause() { running = false; surface.removeOnLayoutChangeListener(layoutListener); Framework.nativeCb6JarticListener(null, 0, 0); latest = null; view.onPause(); }
  public void stop() { view.onStop(); }
  public void close() {
    closed = true; surface.removeOnLayoutChangeListener(layoutListener); if (running) Framework.nativeCb6JarticListener(null, 0, 0); running = false; latest = null;
    view.onDestroy(); ((ViewGroup)view.getParent()).removeView(view);
  }
}
