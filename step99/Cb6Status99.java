package app.organicmaps;

import android.app.Activity;
import android.view.*;
import android.widget.*;
import android.os.SystemClock;
import java.util.function.LongSupplier;

/** Activity-owned preview. Never schedules routing or changes selection on the UI thread. */
final class Cb6Status99 implements Cb6Orbis97.Access {
  private final Cb6Panel98 panel=new Cb6Panel98();
  private final LongSupplier token;
  private final Cb6TrafficLabel98 label;
  private boolean visible;
  Cb6Status99(Activity owner,LongSupplier token){
    this.token=token;
    int dp=Math.max(1,Math.round(owner.getResources().getDisplayMetrics().density));
    TextView text=new TextView(owner);
    text.setVisibility(View.GONE);
    text.setClickable(false);
    text.setTextColor(0xffffffff);
    text.setBackgroundColor(0xe6243444);
    text.setTextSize(14);
    text.setPadding(10*dp,5*dp,10*dp,5*dp);
    FrameLayout.LayoutParams params=new FrameLayout.LayoutParams(-2,-2,Gravity.TOP|Gravity.CENTER_HORIZONTAL);
    params.topMargin=80*dp;
    owner.addContentView(text,params);
    label=new Cb6TrafficLabel98(text,panel,this);
  }
  void start(){visible=true;label.start();}
  void stop(){visible=false;label.stop();}
  void reset(){panel.clear();label.refresh();}
  void bound(long generation,long expires,double seconds){
    if(!visible||generation!=token.getAsLong())return;
    panel.clear();
    long remaining=expires*1000L-System.currentTimeMillis();
    if(remaining>0&&remaining<=900000&&Double.isFinite(seconds)&&seconds>0){
      panel.incidents("一般②　"+Math.round(seconds/60.0)+"分（試験値）",generation,
        SystemClock.elapsedRealtime()+remaining);
    }
    label.refresh();
  }
  public long routeGeneration(){return token.getAsLong();}
  public long elapsedMs(){return SystemClock.elapsedRealtime();}
  public boolean foregroundOnline(){return visible;}
  // No provider permission or quota is supplied by this local display.
  public boolean freemiumVerified(){return false;}
  public boolean displayLicensed(){return false;}
  public int remaining(boolean detail){return 0;}
  public int remainingDriveMinutes(){return 0;}
}
