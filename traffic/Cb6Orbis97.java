package app.organicmaps;

import java.io.*;
import java.net.URL;
import java.util.*;
import static app.organicmaps.Cb6TomTomFree.*;

/** Isolated Orbis v2 display adapter. One serial worker per account.
 * No routing export, disk response cache, synthetic import, or embedded credential. */
public final class Cb6Orbis97 {
  public interface Access {
    boolean foregroundOnline();
    boolean freemiumVerified();
    boolean displayLicensed();
    int remaining(boolean details);
    int remainingDriveMinutes();
    long elapsedMs();
    long routeGeneration();
  }
  public interface Display {
    // Synchronous, transient display only. Clear all layers on offline, expiry or route change.
    void tile(Kind kind,String xyz,byte[] pbf,long generation,long expires);
    void incidents(String text,long generation,long expires);
    void expire(long now);
    void clear();
  }
  interface Transport { Reply get(URL url, Kind kind) throws IOException; }
  public static final class Reply {
    final int status;
    final byte[] body;
    final long retry;
    Reply(int s,byte[] b,long delay){status=s;body=b;retry=delay;}
  }
  static final String BASE="https://api.tomtom.com/maps/orbis/traffic/";
  static URL endpoint(Request r) throws IOException {
    if(r.kind==Kind.DETAILS){
      String[] p=r.area.split(",",-1);
      if(p.length!=4)throw new IOException();
      double[] b=new double[4];
      for(int i=0;i<4;i++){
        if(!p[i].matches("-?[0-9]{1,3}(\\.[0-9]{1,9})?"))throw new IOException();
        b[i]=Double.parseDouble(p[i]);
      }
      if(b[0]<-180||b[2]>180||b[1]<-90||b[3]>90||b[0]>=b[2]||b[1]>=b[3]
          ||(b[2]-b[0])*(b[3]-b[1])*112*112>10000)throw new IOException();
      return new URL(BASE+"incidents/details?apiVersion=2&timeValidity=present&bbox="+r.area);
    }
    if(!r.area.matches("[0-9]{1,2}/[0-9]{1,7}/[0-9]{1,7}"))throw new IOException();
    String[] p=r.area.split("/");
    int z=Integer.parseInt(p[0]);
    if(z>22||Integer.parseInt(p[1])>=(1<<z)||Integer.parseInt(p[2])>=(1<<z))throw new IOException();
    return new URL(BASE+(r.kind==Kind.FLOW?"flow":"incidents")+"/vector/tile/"+r.area+"?apiVersion=2");
  }
  // Portal terms (2026-12-01): no live navigation/automotive grant.
  // Fixtures only. No network provider or credential integration in this build.
  private final Access access;
  private final Display display;
  private final Transport network;
  private final Cb6TomTomFree budget;
  private long generation=-1;
  Cb6Orbis97(Access a,Display d,Transport t,Ledger ledger){
    access=a;display=d;network=t;budget=new Cb6TomTomFree(ledger);
  }
  private boolean ready(){
    return access.foregroundOnline()&&access.freemiumVerified()&&access.displayLicensed();
  }
  public synchronized void tick(){
    if(!ready()||generation!=access.routeGeneration())clear();
    else display.expire(access.elapsedMs());
  }
  private void clear(){display.clear();}
  // Pump from the foreground worker at >=250 ms intervals. Re-plan on each tick.
  public synchronized boolean pump(List<String> ordered,String box,long expectedGeneration){
    tick();
    if(!ready()||expectedGeneration!=access.routeGeneration())return false;
    generation=expectedGeneration;
    int minutes=access.remainingDriveMinutes();
    List<Request> list=plan(ordered,box,true,true,true,true,access.remaining(false),access.remaining(true),minutes);
    // Prioritize the detail request so a moving viewport cannot starve it.
    if(!list.isEmpty()&&list.get(list.size()-1).kind==Kind.DETAILS)Collections.rotate(list,1);
    for(Request r:list){
      URL u;
      try{u=endpoint(r);}catch(IOException invalid){continue;}
      boolean detail=r.kind==Kind.DETAILS;
      long start=access.elapsedMs();
      if(!budget.claim(r,start,minutes,access.remaining(detail),ready()&&generation==access.routeGeneration()))continue;
      Reply reply=null;
      try{
        reply=network.get(u,r.kind);
        budget.response(reply.status,access.elapsedMs(),reply.retry);
        long until=start+(detail?300000L:60000L);
        if(!ready()||generation!=access.routeGeneration()||access.elapsedMs()>=until
            ||reply.status!=200||reply.body.length==0){clear();return false;}
        if(detail)display.incidents(Cb6Incident97.summary(reply.body),generation,until);
        else display.tile(r.kind,r.area,reply.body,generation,until);
        return true;
      }catch(Exception ignored){
        budget.response(503,access.elapsedMs(),60000);clear();return false;
      }finally{if(reply!=null)Arrays.fill(reply.body,(byte)0);}
    }
    return false;
  }
}
