package app.organicmaps.cb6.jartic;

import android.graphics.Color;
import android.view.View;
import android.view.TextureView;
import android.widget.RelativeLayout;
import app.organicmaps.sdk.Framework;
import org.maplibre.android.MapLibre;
import org.maplibre.android.maps.*;
import org.maplibre.android.camera.*;
import org.maplibre.android.geometry.LatLng;
import org.maplibre.android.style.layers.*;
import org.maplibre.android.style.sources.VectorSource;
import java.io.*;
import java.util.Arrays;
import org.json.JSONObject;

public final class JarticOverlay implements AutoCloseable {
  private final MapView overlay;
  private final View base;
  private MapLibreMap nativeMap;
  private boolean running, ready, reported;
  private double[] previous;
  private final Runnable tick = new Runnable() {
    public void run() {
      if (!running) return;
      if (ready && base.getWidth()>0 && base.getHeight()>0) {
        double[] s=Framework.nativeCb6JarticCamera(base.getWidth(),base.getHeight());
        if(s!=null && s.length==5 && !Arrays.equals(s,previous)) {
          double step=Math.hypot(s[2],s[3])*base.getResources().getDisplayMetrics().density;
          if(step>0 && Double.isFinite(step) && Double.isFinite(s[0]) && Double.isFinite(s[1])) {
            nativeMap.moveCamera(CameraUpdateFactory.newCameraPosition(new CameraPosition.Builder()
              .target(new LatLng(s[0],s[1])).zoom(Math.log(360/(512*step))/Math.log(2))
              .bearing(Math.toDegrees(Math.atan2(s[3],s[2]))).tilt(0).build()));
            overlay.setAlpha(s[4]>=0 && s[4]<200 ? 1f:0f);
            previous=s;
          }
        }
      }
      overlay.postDelayed(this,100);
    }
  };
  public JarticOverlay(RelativeLayout parent, View base) {
    this.base=base;
    MapLibre.getInstance(parent.getContext());
    overlay=new MapView(parent.getContext(),new MapLibreMapOptions().textureMode(true).foregroundLoadColor(Color.TRANSPARENT)) {
      @Override public boolean dispatchTouchEvent(android.view.MotionEvent e){return false;}
    };
    overlay.setBackgroundColor(Color.TRANSPARENT);
    if(overlay.getChildAt(0) instanceof TextureView) ((TextureView)overlay.getChildAt(0)).setOpaque(false);
    overlay.setAlpha(0f);
    parent.addView(overlay,parent.indexOfChild(base)+1,new RelativeLayout.LayoutParams(-1,-1));
    overlay.onCreate(null);
    overlay.getMapAsync(m -> {
      nativeMap=m;
      m.getUiSettings().setAllGesturesEnabled(false);
      m.getUiSettings().setCompassEnabled(false);
      m.getUiSettings().setLogoEnabled(false);
      m.getUiSettings().setAttributionEnabled(false);
      try {
        File dir=new File(parent.getContext().getFilesDir(),"jartic"); dir.mkdirs();
        File pm=new File(dir,"regulation.pmtiles");
        File tmp=new File(dir,"regulation.tmp");
        try(InputStream in=parent.getContext().getAssets().open("jartic/regulation.pmtiles"); OutputStream out=new FileOutputStream(tmp)){
          byte[] buf=new byte[65536]; int n; while((n=in.read(buf))!=-1)out.write(buf,0,n);
        }
        if(!tmp.renameTo(pm))throw new IOException("PMTiles rename");
        String url="pmtiles://"+pm.toURI().toString().replace("file:/","file:///");
        String style="{\"version\":8,\"sources\":{\"reg\":{\"type\":\"vector\",\"url\":"+JSONObject.quote(url)+"}},\"layers\":[]}";
        m.setStyle(new Style.Builder().fromJson(style), st -> {
          CircleLayer point=new CircleLayer("signal-point","reg");
          point.setSourceLayer("signal");
          point.setProperties(PropertyFactory.circleColor(Color.RED),PropertyFactory.circleRadius(4f));
          st.addLayer(point);
          ready=true;
          android.util.Log.i("CB6-JARTIC","NATIVE_SOURCE_READY");
        });
        overlay.addOnDidFinishRenderingFrameListener((fully,encoding,rendering)->{
          if(ready && !reported && overlay.getAlpha()>0 && !m.queryRenderedFeatures(new android.graphics.RectF(0,0,overlay.getWidth(),overlay.getHeight()),"signal-point").isEmpty()){
            reported=true;android.util.Log.i("CB6-JARTIC","SIGNAL_RENDERED");
          }
        });
      }catch(Exception e){android.util.Log.e("CB6-JARTIC","native source",e);}
    });
  }
  public void resume(){if(!running){running=true;overlay.onStart();overlay.onResume();overlay.post(tick);}}
  public void pause(){if(running){running=false;overlay.removeCallbacks(tick);overlay.onPause();overlay.onStop();}}
  public void close(){pause();overlay.onDestroy();((android.view.ViewGroup)overlay.getParent()).removeView(overlay);}
}
