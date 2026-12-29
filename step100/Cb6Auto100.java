package app.organicmaps;

import android.os.Handler;
import android.os.Looper;
import app.organicmaps.sdk.Framework;
import app.organicmaps.sdk.routing.RoutingController;

final class Cb6Auto100 implements Cb6Refresh100.Listener {
  static final Cb6Refresh100 EVENTS=new Cb6Refresh100(
      ()->System.currentTimeMillis()/1000,
      action->new Handler(Looper.getMainLooper()).post(action));
  public long selection(){return Framework.nativeCb6SelectionVersion();}
  public boolean navigating(){
    RoutingController c=RoutingController.get();
    return c.isNavigating()&&c.isVehicleRouterType();
  }
  public boolean rebuild(long version){
    return RoutingController.get().cb6TrafficReplan100(version);
  }
}
