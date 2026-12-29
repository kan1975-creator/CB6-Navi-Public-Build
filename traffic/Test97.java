package app.organicmaps;

import java.util.*;
import static app.organicmaps.Cb6TomTomFree.*;
import static app.organicmaps.Cb6Orbis97.*;

public final class Test97 implements Access,Display {
  long time,gen=1,until;
  int calls,reserved,tiles;
  boolean permission,free=true,online=true,move;
  String text;
  byte[] raw;
  int status=200;
  public long elapsedMs(){return time;}
  public long routeGeneration(){return gen;}
  public int remaining(boolean detail){return 500;}
  public int remainingDriveMinutes(){return 20;}
  public boolean foregroundOnline(){return online;}
  public boolean freemiumVerified(){return free;}
  public boolean displayLicensed(){return permission;}
  public void clear(){text=null;tiles=0;}
  public void expire(long t){if(t>=until)text=null;}
  public void incidents(String s,long g,long expiry){text=s;until=expiry;}
  public void tile(Kind k,String xyz,byte[] data,long g,long e){tiles++;}
  static void ok(boolean b){if(!b)throw new AssertionError();}
  void test(){
    Cb6Orbis97 c=new Cb6Orbis97(this,this,(u,k)->{
      ok(++calls==reserved&&u.getHost().equals("api.tomtom.com")&&!u.toString().contains("key="));
      if(move)gen++;
      raw=k==Kind.DETAILS?"{\"incidents\":[{\"properties\":{\"iconCategory\":\"roadClosed\"}},{\"properties\":{\"iconCategory\":\"accident\"}}]}".getBytes():new byte[]{7};
      return new Reply(status,raw,0);
    },(detail,cap)->{reserved++;return true;});
    List<String> q=Arrays.asList("12/3656/1500");
    String b="141.3,43,141.4,43.1";
    ok(!c.pump(q,b,1)&&calls==0);
    permission=true;free=false;
    ok(!c.pump(q,b,1)&&reserved==0);
    free=true;
    ok(!c.pump(Arrays.asList("23/1/1"),"invalid",1)&&calls==0);
    ok(c.pump(q,b,1)&&text.contains("通行止め1件")&&text.contains("事故1件"));
    for(byte x:raw)ok(x==0);
    time=249;ok(!c.pump(q,b,1)&&calls==1);
    time=250;ok(c.pump(q,b,1)&&tiles==1);
    time=500;ok(c.pump(q,b,1)&&tiles==2);
    time=300000;c.tick();ok(text==null);
    move=true;ok(!c.pump(q,b,1)&&text==null&&tiles==0);
    move=false;time+=1000;status=429;
    ok(!c.pump(q,b,2)&&calls==5);
    time+=600000;ok(!c.pump(q,b,2)&&calls==5);
    System.out.println("PASS gates, validation, detail labels, buffer wipe, paced tiles, expiry, stale route, 429; mock attempts="+calls);
  }
  public static void main(String[] args){new Test97().test();}
}
