package app.organicmaps;

import java.util.*;
import vector_tile.VectorTile.Tile;
import static app.organicmaps.Cb6TomTomFree.Kind;

public final class TestPanel98 implements Cb6Orbis97.Access {
  long now,gen=1;
  boolean online=true;
  public boolean foregroundOnline(){return online;}
  public boolean freemiumVerified(){return true;}
  public boolean displayLicensed(){return true;}
  public int remaining(boolean d){return 1000;}
  public int remainingDriveMinutes(){return 30;}
  public long elapsedMs(){return now;}
  public long routeGeneration(){return gen;}
  static byte[] make(String k, Tile.Value.Builder v){
    Tile.Feature.Builder f=Tile.Feature.newBuilder().setType(Tile.GeomType.POINT)
      .addGeometry(9).addGeometry(2).addGeometry(4).addTags(0).addTags(0);
    return Tile.newBuilder().addLayers(Tile.Layer.newBuilder().setVersion(2).setName("fixture")
      .addKeys(k).addValues(v).addFeatures(f)).build().toByteArray();
  }
  static void ok(boolean b){if(!b)throw new AssertionError();}
  void test(){
    Cb6Panel98 p=new Cb6Panel98();
    Cb6Orbis97 c=new Cb6Orbis97(this,p,(url,kind)->new Cb6Orbis97.Reply(200,
      kind==Kind.FLOW?make("relative_speed",Tile.Value.newBuilder().setDoubleValue(.7)):
      make("icon_category_0",Tile.Value.newBuilder().setStringValue("accident")),0),(detail,cap)->true);
    List<String> list=Collections.singletonList("12/3655/1501");
    ok(c.pump(list,null,gen));
    now=250;ok(c.pump(list,null,gen));
    p.tile(Kind.INCIDENT_TILE,"12/3655/1502",make("icon_category_1",Tile.Value.newBuilder().setStringValue("accident")),gen,60250);
    p.tile(Kind.FLOW,"12/3655/1503",make("road_closure",Tile.Value.newBuilder().setBoolValue(true)),gen,59000);
    String s=p.render(now,gen,true);
    ok(s.equals("模擬交通情報　周辺　通行止め　事故　速度低下"));
    System.out.println(s);
    ok(p.render(60000,gen,true).equals("模擬交通情報　周辺　事故"));
    ok(p.render(60250,gen,true).isEmpty());
    p.incidents("事故1件",gen,90000);
    now=61000;gen++;c.tick();
    ok(p.render(now,gen,true).isEmpty());
    p.incidents("stale",gen-1,90000);
    ok(p.render(now,gen,true).isEmpty());
    p.tile(Kind.FLOW,"12/3655/1501",make("relative_speed",Tile.Value.newBuilder().setDoubleValue(.8)),gen,70000);
    ok(p.render(now,gen,true).isEmpty());
    p.incidents("工事1件",gen,90000);online=false;c.tick();
    ok(p.render(now,gen,true).isEmpty());
    try{p.tile(Kind.FLOW,"bad",new byte[]{-1},gen,70000);throw new AssertionError();}
    catch(IllegalArgumentException expected){}
    System.out.println("PASS MVT display, deduplication, expiry, generation, stale callback, speed boundary, offline, malformed input");
  }
  public static void main(String[] args){new TestPanel98().test();}
}
