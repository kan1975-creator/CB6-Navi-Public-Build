package app.organicmaps.cb6.jartic;

import android.graphics.Color;
import android.view.View;
import android.view.ViewGroup;
import android.widget.RelativeLayout;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import app.organicmaps.sdk.Framework;
import java.io.*;
import java.util.*;

/** Candidate host; attach only after old signal renderer is disabled. */
public final class JarticOverlay implements AutoCloseable {
  private final WebView web;
  private final View map;
  private boolean ready, running;
  private String previous = "";
  private boolean cameraLogged;
  private final Runnable tick = new Runnable() {
    @Override public void run() {
      if (!running) return;
      if (ready && map.getWidth()>0 && map.getHeight()>0) {
        double[] sample=Framework.nativeCb6JarticCamera(map.getWidth(),map.getHeight());
        if (sample!=null && sample.length==5) {
          boolean valid=true; for(double d:sample) valid &= Double.isFinite(d);
          String value=Arrays.toString(sample);
          if(valid && !value.equals(previous)) {
            web.evaluateJavascript("typeof window.cb6Camera === 'function' ? window.cb6Camera("+value+") : false", result -> { if ("true".equals(result)) { previous=value; if(!cameraLogged){cameraLogged=true;android.util.Log.i("CB6-JARTIC","camera accepted");} } });
          }
        }
      }
      web.postDelayed(this, 100);
    }
  };
  public JarticOverlay(RelativeLayout parent, View map) {
    this.map=map;
    web=new WebView(parent.getContext()) {
      @Override public boolean dispatchTouchEvent(android.view.MotionEvent e){return false;}
    };
    web.setBackgroundColor(Color.TRANSPARENT);
    web.setLayerType(View.LAYER_TYPE_HARDWARE,null);
    web.setWebChromeClient(new android.webkit.WebChromeClient(){
      @Override public boolean onConsoleMessage(android.webkit.ConsoleMessage m){
        android.util.Log.i("CB6-JARTIC",m.message()+" line "+m.lineNumber()); return true;
      }
    });
    web.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS);
    web.setFocusable(false);
    web.getSettings().setJavaScriptEnabled(true);
    web.getSettings().setAllowFileAccess(false);
    web.getSettings().setAllowContentAccess(false);
    web.setWebViewClient(new WebViewClient(){
      @Override public void onPageFinished(WebView v,String url){ready=true; previous=""; android.util.Log.i("CB6-JARTIC","page loaded "+url);}
      @Override public void onReceivedError(WebView v,WebResourceRequest r,android.webkit.WebResourceError e){android.util.Log.e("CB6-JARTIC","WebView error "+e.getDescription());}
      @Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest r){return true;}
      @Override public WebResourceResponse shouldInterceptRequest(WebView v,WebResourceRequest r){
        android.net.Uri u=r.getUrl();
        android.util.Log.d("CB6-JARTIC","request "+r.getMethod()+" "+u); if(!"https".equals(u.getScheme()) || !"cb6-jartic.local".equals(u.getHost())) return new WebResourceResponse("text/plain","UTF-8",403,"Forbidden",Collections.emptyMap(),null);
        String path=u.getPath();
        if(path==null || path.contains("..")) return new WebResourceResponse("text/plain","UTF-8",404,"Not Found",Collections.emptyMap(),null);
        try {
          if(path.equals("/regulation.pmtiles")) {
            android.content.res.AssetFileDescriptor fd=v.getContext().getAssets().openFd("jartic/regulation.pmtiles");
            long size=fd.getLength(); String range=null; for(Map.Entry<String,String> h:r.getRequestHeaders().entrySet()) if("Range".equalsIgnoreCase(h.getKey())) range=h.getValue();
            long start=0,end=size-1; boolean partial=range!=null;
            if(partial){if(!range.matches("bytes=[0-9]+-[0-9]*")){fd.close();throw new IOException("range");}String[] parts=range.substring(6).split("-",-1);start=Long.parseLong(parts[0]);if(!parts[1].isEmpty())end=Math.min(end,Long.parseLong(parts[1]));}
            if(start>end){fd.close();throw new IOException("range");}
            FileInputStream in=fd.createInputStream(); in.getChannel().position(fd.getStartOffset()+start);
            final long count=end-start+1;
            InputStream bounded=new FilterInputStream(in){long left=count;public int read()throws IOException{if(left==0)return -1;int n=super.read();if(n>=0)left--;return n;}public int read(byte[] b,int o,int l)throws IOException{if(left==0)return -1;int n=super.read(b,o,(int)Math.min(l,left));if(n>0)left-=n;return n;}};
            Map<String,String> headers=new HashMap<>();headers.put("Accept-Ranges","bytes"); headers.put("Cache-Control","no-store"); headers.put("Access-Control-Allow-Origin","https://cb6-jartic.local"); headers.put("Access-Control-Expose-Headers","Content-Range, Content-Length, Accept-Ranges"); android.util.Log.i("CB6-JARTIC","range "+start+"-"+end); if(start==0) android.util.Log.i("CB6-JARTIC","PMTiles header response "+(partial?206:200)+" size="+size);headers.put("Content-Length",Long.toString(count));if(partial)headers.put("Content-Range","bytes "+start+"-"+end+"/"+size);
            return new WebResourceResponse("application/octet-stream",null,partial?206:200,partial?"Partial Content":"OK",headers,bounded);
          }
          String mime=path.endsWith(".js")?"application/javascript":path.endsWith(".css")?"text/css":path.endsWith(".json")?"application/json":path.endsWith(".png")?"image/png":"text/html";
          return new WebResourceResponse(mime,null,v.getContext().getAssets().open("jartic"+path));
        } catch(Exception e){android.util.Log.e("CB6-JARTIC","asset "+path,e);return new WebResourceResponse("text/plain","UTF-8",404,"Not Found",Collections.emptyMap(),null);}
      }
    });
    parent.addView(web,parent.indexOfChild(map)+1,new RelativeLayout.LayoutParams(-1,-1));
    android.util.Log.i("CB6-JARTIC","overlay attached");
    web.loadUrl("https://cb6-jartic.local/index.html");
  }
  public void resume(){if(!running){running=true;web.post(tick);}}
  public void pause(){running=false;web.removeCallbacks(tick);}
  public void close(){pause();((ViewGroup)web.getParent()).removeView(web);web.destroy();}
}
