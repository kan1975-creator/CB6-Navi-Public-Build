package app.organicmaps;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

/** Private broker output for a single graph build. Never reuse a native route index. */
final class Cb6ValhallaChoices {
  interface Guidance {
    // Must atomically compare the full directed geometry, generation and mode before switching.
    boolean selectIfCurrent(long generation, String polyline6, int policy);
  }
  static final class Route {
    final int index, unknown;
    final double metres, seconds, weight;
    final boolean motorway, certifiedSection;
    final String ic, shape;
    String packet;
    Route(DataInputStream in) throws IOException {
      index=in.readInt(); metres=in.readDouble(); seconds=in.readDouble(); weight=in.readDouble();
      motorway=in.readBoolean(); certifiedSection=in.readBoolean(); unknown=in.readInt();
      ic=string(in,4096); shape=string(in,524288);
      if(index<0 || index>2 || unknown<0 || !(metres>0 && metres<5000000) ||
         !(seconds>0 && seconds<604800) || !Double.isFinite(weight) || weight<0 ||
         !shape.matches("[?-~]+") || ic.indexOf('\t')>=0 || ic.indexOf('\n')>=0)
        throw new IOException("Invalid candidate");
    }
    boolean eligible(int policy) {
      if(unknown!=0)return false;
      switch(policy) {
        case 0:return index==0;
        case 1:return motorway && certifiedSection;
        case 2:return !motorway;
        case 3:return true;
        default:return false;
      }
    }
  }
  private static String string(DataInputStream in,int max) throws IOException {
    int n=in.readInt(); if(n<0 || n>max)throw new IOException("Invalid length");
    byte[] bytes=new byte[n];in.readFully(bytes);return new String(bytes,StandardCharsets.UTF_8);
  }
  static List<Route> decode(InputStream stream)throws IOException{
    DataInputStream in=new DataInputStream(stream);
    if(in.readInt()!=0x43423631 || in.readLong()!=50466133612L)throw new IOException("Wrong graph");
    int n=in.readInt(); if(n<0 || n>3)throw new IOException("Invalid count");
    List<Route> out=new ArrayList<>(); Set<String> shapes=new HashSet<>(); Set<Integer> ids=new HashSet<>();
    for(int j=0;j<n;j++){
      Route r=new Route(in);
      if(!shapes.add(r.shape) || !ids.add(r.index))throw new IOException("Duplicate route");
      out.add(r);
    }
    if(in.read()!=-1)throw new IOException("Unexpected trailing data");
    return Collections.unmodifiableList(out);
  }
  private long generation;
  private int selected=-1, mode=-1;
  private Guidance guidance;
  private List<Route> routes=Collections.emptyList();
  long begin(boolean clearPolicy) {
    routes=Collections.emptyList(); guidance=null;selected=-1;
    if(clearPolicy)mode=-1;
    return ++generation;
  }
  long token(){return generation;}
  void markImported(int index,int policy){selected=index;mode=policy;}
  int policy(){return mode;}
  boolean ready(){return guidance!=null;}
  boolean attach(long token,List<Route> result,Guidance target) {
    if(token!=generation || target==null || ready() || result.isEmpty())return false;
    for(Route r:result)if(r.unknown!=0)return false;
    routes=new ArrayList<>(result);guidance=target;return true;
  }
  boolean select(long token,int id,int policy) {
    if(token!=generation || !ready())return false;
    for(Route r:routes)if(r.index==id && r.eligible(policy)){
      if(!guidance.selectIfCurrent(token,r.shape,policy) || generation!=token)return false;
      selected=id;mode=policy;return true;
    }
    return false;
  }
  String[] rows(){
    List<String> rows=new ArrayList<>();Set<Integer> used=new HashSet<>();
    for(int slot=0;slot<5;slot++){
      int p=Math.min(slot,3);
      Route best=null;
      for(Route r:routes)if(r.eligible(p) && (p!=3 || !used.contains(r.index)) &&
          (best==null || (p==2 && used.contains(best.index) && !used.contains(r.index)) ||
            ((p!=2 || used.contains(best.index)==used.contains(r.index)) && r.seconds<best.seconds)))best=r;
      if(best==null){if(p<3)rows.add(p+"\t-1");continue;}
      used.add(best.index);
      rows.add(p+"\t"+best.index+"\t"+(selected==best.index && mode==p?1:0)+"\t"+best.metres+
               "\t"+best.seconds+"\t0\t"+(best.certifiedSection?1:0)+"\t"+best.ic);
    }
    return rows.toArray(new String[0]);
  }
}
