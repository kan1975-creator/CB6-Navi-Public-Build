package app.organicmaps;

import android.os.SystemClock;
import android.view.View;
import android.widget.TextView;

/** Attach to a dedicated label on the main thread in onStart; stop in onStop.
 * Route generations are monotonic. Call refresh on route change or offline transition. */
public final class Cb6TrafficLabel98 implements Runnable {
  private final TextView label;
  private final Cb6Panel98 model;
  private final Cb6Orbis97.Access state;
  private boolean running;
  public Cb6TrafficLabel98(TextView label,Cb6Panel98 model,Cb6Orbis97.Access state){
    this.label=label;this.model=model;this.state=state;
  }
  public void start(){if(!running){running=true;run();}}
  public void stop(){
    running=false;label.removeCallbacks(this);
    model.clear();label.setText("");label.setVisibility(View.GONE);
  }
  public void refresh(){
    if(!running)return;
    String s=model.render(SystemClock.elapsedRealtime(),state.routeGeneration(),
      state.foregroundOnline()&&state.displayLicensed()&&state.freemiumVerified());
    if(!s.contentEquals(label.getText()))label.setText(s);
    int visibility=s.isEmpty()?View.GONE:View.VISIBLE;
    if(label.getVisibility()!=visibility)label.setVisibility(visibility);
  }
  public void run(){
    if(!running)return;
    refresh();label.postDelayed(this,1000);
  }
}
