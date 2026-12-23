package app.organicmaps;
import org.json.*;
import java.util.*;
import java.io.*;
final class Cb6Fare {
  static final long GRAPH=50466133612L;
  private final Set<Long> paid=new HashSet<>(),free=new HashSet<>(),partial=new HashSet<>();
  private final List<long[]> chains=new ArrayList<>();
  private static void ids(JSONArray a,Set<Long> dest)throws JSONException {
    for(int i=0;i<a.length();i++)dest.add(a.getLong(i));
  }
  Cb6Fare(JSONObject data)throws JSONException {
    if(data.getLong("graph")!=GRAPH)throw new JSONException("graph mismatch");
    ids(data.getJSONArray("paid"),paid);ids(data.getJSONArray("free"),free);ids(data.getJSONArray("partial"),partial);
    if(!Collections.disjoint(free,paid) || free.size()!=317 || paid.size()!=7 ||
       partial.size()!=5 || data.getJSONArray("access").length()!=6)throw new JSONException("Unverified coverage");
    JSONArray access=data.getJSONArray("access");
    for(int i=0;i<access.length();i++){
      JSONArray a=access.getJSONObject(i).getJSONArray("chain");
      long[] c=new long[a.length()];
      for(int j=0;j<c.length;j++)c[j]=a.getLong(j);
      chains.add(c);
    }
  }
  static class Audit {
    int express,access,ordinary,unknown,paid;
    boolean ok(){return paid==0 && unknown==0 && ordinary+access+express>0;}
    public String toString(){return express+" "+access+" "+ordinary+" "+unknown+" "+paid;}
  }
  private static boolean express(JSONObject e)throws JSONException {
    if(e.getString("road_class").equals("motorway"))return true;
    JSONArray a=e.optJSONArray("names");
    if(a!=null)for(int i=0;i<a.length();i++){
      String s=a.getString(i);
      if(s.matches("E[0-9]+[A-Z]?")||s.contains("高速道路")||s.contains("自動車道")||s.contains("料金所")||s.contains("有料道路"))return true;
    }
    return false;
  }
  private boolean connection(JSONArray a,int i,int end)throws JSONException{
    if(i==0 || end==a.length())return false;
    for(long[] c:chains){
      if(c.length!=end-i+2)continue;
      int k=0;
      while(k<c.length && c[k]==a.getJSONObject(i-1+k).getLong("id"))k++;
      if(k==c.length)return true;
    }
    return false;
  }
  Audit inspect(JSONArray a)throws JSONException{
    Audit t=new Audit();
    for(int i=0;i<a.length();){
      JSONObject e=a.getJSONObject(i);long id=e.getLong("id");String use=e.getString("use");
      if(use.equals("ramp")){
        int end=i;
        boolean clean=true,marked=false;
        while(end<a.length() && a.getJSONObject(end).getString("use").equals("ramp")){
          JSONObject z=a.getJSONObject(end++);long k=z.getLong("id");
          if(Cb6Pending.has(k))clean=false;
          if(paid.contains(k)||z.getBoolean("toll")){t.paid++;clean=false;}
          if(partial.contains(k)||k<=0)clean=false;
          marked|=express(z)||free.contains(k);
        }
        if(clean && connection(a,i,end))t.access+=end-i;
        else if(clean && !marked && i>0 && end<a.length() &&
                !free.contains(a.getJSONObject(i-1).getLong("id")) && !free.contains(a.getJSONObject(end).getLong("id")) && !express(a.getJSONObject(i-1)) && !express(a.getJSONObject(end)))t.ordinary+=end-i;
        else t.unknown+=end-i;
        i=end;continue;
      }
      if(id<=0 || partial.contains(id) || Cb6Pending.has(id))t.unknown++;
      else if(paid.contains(id))t.paid++;
      else if(free.contains(id)){if(express(e))t.express++;else t.ordinary++;}
      else if(e.getBoolean("toll"))t.paid++;
      else if(express(e)||!(use.equals("road")||use.equals("service_road")||use.equals("driveway")||use.equals("turn_channel")))t.unknown++;
      else t.ordinary++;
      i++;
    }
    return t;
  }
}
