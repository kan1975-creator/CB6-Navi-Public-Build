package app.organicmaps;
import java.io.*;
import java.nio.file.*;
import java.util.*;
import org.json.*;

/** New, synthetic supplement-quality tests only. No prior 19 checks and no real policy data. */
public final class SupplementQualityContract {
  private static final long B=9000000000000000L;
  private static int count=0;
  static void check(boolean ok,String label){
    if(!ok)throw new AssertionError(label);
    System.out.println("PASS "+label);count++;
  }
  static JSONObject fixturePolicy(){
    JSONArray free=new JSONArray(),paid=new JSONArray(),partial=new JSONArray(),access=new JSONArray();
    for(int i=0;i<317;i++)free.put(B+i);
    for(int i=0;i<7;i++)paid.put(B+1000+i);
    for(int i=0;i<5;i++)partial.put(B+2000+i);
    for(int i=0;i<6;i++)access.put(new JSONObject().put("chain",new JSONArray().put(B+8000+i).put(B+9000+i).put(B+i)));
    return new JSONObject().put("graph",Cb6Fare.GRAPH).put("free",free).put("paid",paid).put("partial",partial).put("access",access);
  }
  static final String A="????",F="??A?",GOOD="??B?",PAID="??C?",LONG="??D?",SLOW="??E?",NEXT="??F?";
  static JSONObject trip(String shape,double km,double seconds,boolean motorway){
    JSONObject s=new JSONObject().put("length",km).put("time",seconds).put("time_unweighted",seconds).put("cost",seconds).put("has_highway",motorway);
    JSONObject m=new JSONObject().put("begin_shape_index",0).put("end_shape_index",1).put("type",1).put("travel_mode","drive").put("time_unweighted",seconds);
    return new JSONObject().put("trip",new JSONObject().put("summary",s).put("units","kilometers").put("legs",new JSONArray().put(new JSONObject().put("shape",shape).put("maneuvers",new JSONArray().put(m)))));
  }
  static JSONObject response(JSONObject... trips){
    JSONObject root=trips[0];JSONArray a=new JSONArray();for(int i=1;i<trips.length;i++)a.put(trips[i]);
    return root.put("alternates",a);
  }
  static JSONObject edge(String shape){
    long id=B+5000+shape.charAt(2);boolean motorway=false;
    if(shape.equals(F)){id=B;motorway=true;}
    else if(shape.equals(PAID)){id=B+1000;motorway=true;}
    return new JSONObject().put("edges",new JSONArray().put(new JSONObject().put("id",id).put("use","road").put("road_class",motorway?"motorway":"primary").put("toll",false).put("names",new JSONArray())));
  }
  static class Fake implements Cb6Engine.Backend {
    int routeCalls=0,traceCalls=0;int scenario;Set<String> traceShapes=new HashSet<>();List<Double> profiles=new ArrayList<>();
    boolean restrictionsPreserved=true;
    Fake(int scenario){this.scenario=scenario;}
    public String call(boolean trace,String request)throws Exception{
      JSONObject r=new JSONObject(request);
      if(trace){traceCalls++;String shape=r.getString("encoded_polyline");traceShapes.add(shape);return edge(shape).toString();}
      routeCalls++;
      JSONObject auto=r.getJSONObject("costing_options").getJSONObject("auto");
      restrictionsPreserved &=auto.getDouble("use_tolls")==0 && !auto.getBoolean("exclude_tolls")
          &&r.getJSONArray("exclude_locations").length()==1&&r.getJSONArray("recostings").length()==1&&r.getJSONArray("locations").length()==2;
      profiles.add(auto.getDouble("use_highways"));
      if(routeCalls==1){
        if(scenario==3)return response(trip(A,100,6000,false),trip(F,105,6200,true),trip(GOOD,120,7200,false)).toString();
        return response(trip(A,100,6000,false),trip(F,105,6200,true)).toString();
      }
      if(scenario==0)return response(trip(LONG,145,7000,false),trip(PAID,110,6500,true),trip(GOOD,120,7200,false)).toString();
      if(scenario==1&&routeCalls==2)return response(trip(SLOW,110,9000,false),trip(A,100,6000,false)).toString();
      if(scenario==1)return response(trip(NEXT,115,6900,false)).toString();
      if(scenario==2&&routeCalls==2)return response(trip(LONG,145,7000,false),trip(PAID,110,6500,true)).toString();
      if(scenario==2&&routeCalls==3)throw new IOException("synthetic optional backend unavailable");
      return response(trip(SLOW,110,9000,false)).toString();
    }
  }
  static File fixture()throws Exception{
    Path dir=Files.createTempDirectory("cb6-new-supplement-fixture");
    Files.writeString(dir.resolve("policy.json"),fixturePolicy().toString());
    JSONObject auto=new JSONObject().put("use_tolls",0).put("use_highways",1).put("exclude_tolls",false);
    JSONObject req=new JSONObject().put("costing","auto").put("costing_options",new JSONObject().put("auto",auto))
        .put("alternates",2).put("linear_cost_factors",new JSONArray()).put("exclude_locations",new JSONArray().put(new JSONObject().put("lat",0).put("lon",0)))
        .put("recostings",new JSONArray().put(new JSONObject().put("costing","auto").put("name","unweighted")));
    Files.writeString(dir.resolve("request.json"),req.toString());Files.writeString(dir.resolve("preferences.json"),"[]");
    return dir.toFile();
  }
  static List<Cb6ValhallaChoices.Route> run(File d,Fake f)throws Exception{return Cb6Engine.query(d,.1,.1,.2,.2,f);}
  public static void main(String[] args)throws Exception{
    File d=fixture();
    try{
      Fake first=new Fake(0);List<Cb6ValhallaChoices.Route> one=run(d,first);
      check(one.size()==3&&one.get(2).shape.equals(GOOD),"new short-response supplement selects bounded valid route");
      check(one.get(0).shape.equals(A)&&one.get(1).shape.equals(F)&&one.get(1).certifiedSection,"new supplement preserves accepted primary and certified free");
      check(!first.traceShapes.contains(LONG)&&first.traceShapes.contains(PAID),"over-distance rejected before trace; paid supplement audited and not selectable");
      check(first.routeCalls==2&&first.profiles.equals(Arrays.asList(1.0,.5))&&first.restrictionsPreserved,"supplement keeps toll options exclusions and recosted ETA");
      Fake second=new Fake(1);List<Cb6ValhallaChoices.Route> two=run(d,second);
      check(two.size()==3&&two.get(2).shape.equals(NEXT)&&second.routeCalls==3&&!second.traceShapes.contains(SLOW),"over-time/duplicate rejected and next bounded profile used");
      check(second.profiles.equals(Arrays.asList(1.0,.5,.25))&&second.restrictionsPreserved,"additional profile order bounded and restrictions retained");
      Fake third=new Fake(2);List<Cb6ValhallaChoices.Route> three=run(d,third);
      check(three.size()==2&&three.get(1).certifiedSection&&third.routeCalls==4,"no safe supplement returns two verified routes rather than bad third");
      Fake fourth=new Fake(3);List<Cb6ValhallaChoices.Route> four=run(d,fourth);
      check(four.size()==3&&fourth.routeCalls==1,"three-route response does not perform additional routing");
      System.out.println("CB6_NEW_SUPPLEMENT_CONTRACT_PASS count="+count+"; synthetic candidate fixtures; no actual geography or device result");
    }finally{
      Files.deleteIfExists(d.toPath().resolve("policy.json"));Files.deleteIfExists(d.toPath().resolve("request.json"));Files.deleteIfExists(d.toPath().resolve("preferences.json"));Files.deleteIfExists(d.toPath());
    }
  }
}
