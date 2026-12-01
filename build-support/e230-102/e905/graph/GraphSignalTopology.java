package app.organicmaps.cb6.signals;

import android.content.Context;
import android.location.Location;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.*;

/** Immutable offline membership index; no road traversal at runtime. */
final class GraphSignalTopology {
  private static final double CELL=0.01;
  private static volatile Index cached;
  private static final class Entry {
    final long member,center;
    final double lat,lon,centerLat,centerLon;
    Entry(String[] r) {
      member=Long.parseLong(r[0]); center=Long.parseLong(r[1]);
      lat=Double.parseDouble(r[2]); lon=Double.parseDouble(r[3]);
      centerLat=Double.parseDouble(r[4]); centerLon=Double.parseDouble(r[5]);
      if(member<=0||center<=0||!SignalPolicy.validCoordinate(lat,lon)||!SignalPolicy.validCoordinate(centerLat,centerLon))
        throw new IllegalArgumentException("Invalid graph topology row");
    }
  }
  private static int bin(double v){return (int)Math.floor(v/CELL);}
  private static long key(int y,int x){return ((long)y<<32)|(x&0xffffffffL);}
  private static final class Index {
    final Map<Long,Entry> rows=new HashMap<>();
    final Map<Long,List<Entry>> grid=new HashMap<>();
  }
  private static synchronized Index entries(Context context) throws Exception {
    if(cached!=null)return cached;
    Index idx=new Index();
    try(BufferedReader reader=new BufferedReader(new InputStreamReader(context.getAssets().open("cb6_graph_topology.csv"),StandardCharsets.UTF_8))) {
      if(!"member_id,center_id,member_lat,member_lon,center_lat,center_lon".equals(reader.readLine()))throw new IllegalStateException("Invalid graph topology header");
      String line;
      while((line=reader.readLine())!=null){
        String[] fields=line.split(",",-1);
        if(fields.length!=6)throw new IllegalStateException("Invalid graph topology columns");
        Entry e=new Entry(fields);
        if(idx.rows.put(e.member,e)!=null)throw new IllegalStateException("Duplicate graph member");
      }
    }
    for(Entry e:idx.rows.values()){
      Entry root=idx.rows.get(e.center);
      if(root==null||root.center!=e.center||root.centerLat!=e.centerLat||root.centerLon!=e.centerLon)throw new IllegalStateException("Invalid graph topology root");
      idx.grid.computeIfAbsent(key(bin(e.lat),bin(e.lon)),k->new ArrayList<>()).add(e);
    }
    cached=idx;return idx;
  }
  static void apply(Context context,double lat,double lon,List<SignalSnapshot.Point> points,
      ArrayList<SignalSnapshot.Point> members,ArrayList<SignalSnapshot.Point> centers) throws Exception {
    Index idx=entries(context);
    members.clear();centers.clear();
    Set<Long> seen=new HashSet<>();
    float[] d=new float[1];
    for(SignalSnapshot.Point p:points){
      seen.add(p.id);
      Entry e=idx.rows.get(p.id);if(e==null)continue;
      // Exact OSM member ID is authoritative; coordinate drift does not erase membership.
      members.add(p);centers.add(new SignalSnapshot.Point(e.center,e.centerLat,e.centerLon,p.distance));
    }
    // Conservative bounding rectangle for the existing radius, then exact distance.
    double radius=SignalPolicy.RADIUS_M;
    double dy=(radius+1)/110000.0;
    double maxLat=Math.min(90,Math.abs(lat)+dy);
    double dx=maxLat>=89.99?180:Math.min(180,(radius+1)/(110000.0*Math.cos(Math.toRadians(maxLat))));
    int y0=bin(Math.max(-90,lat-dy)),y1=bin(Math.min(90,lat+dy));
    int x0=bin(lon-dx),x1=bin(lon+dx);
    for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
      int wrapped=x;while(wrapped< -18000)wrapped+=36000;while(wrapped>18000)wrapped-=36000;
      List<Entry> bucket=idx.grid.get(key(y,wrapped));if(bucket==null)continue;
      for(Entry e:bucket){
        if(seen.contains(e.member))continue;
        Location.distanceBetween(lat,lon,e.lat,e.lon,d);
        if(d[0]>radius)continue;
        seen.add(e.member);
        members.add(new SignalSnapshot.Point(e.member,e.lat,e.lon,d[0]));
        centers.add(new SignalSnapshot.Point(e.center,e.centerLat,e.centerLon,d[0]));
      }
    }
  }
}
