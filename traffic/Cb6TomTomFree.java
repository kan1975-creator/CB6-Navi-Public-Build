package app.organicmaps;

import java.util.*;
import java.io.IOException;

/** Offline planner only. One account-wide dispatcher. No API key or provider response stored. */
public final class Cb6TomTomFree {
  public enum Kind { FLOW, INCIDENT_TILE, DETAILS }
  public static final int VECTOR_CAP=180000, DETAIL_CAP=2250;
  public static final class Request {
    public final Kind kind;
    public final String area;
    private final int minMinutes;
    private Request(Kind k,String a,int m){kind=k;area=a;minMinutes=m;}
  }
  // Caller passes deduplicable valid tile keys in order: current, next, remaining route.
  // box is the selected corridor box for incident details, never an API URL.
  public static List<Request> plan(List<String> ahead,String box,boolean active,
      boolean online,boolean permitted,boolean freemium,int vectorsLeft,int detailsLeft,
      int expectedMinutesLeft) {
    List<Request> out=new ArrayList<>();
    if(!active || !online || !permitted || !freemium || expectedMinutesLeft<1) return out;
    int allowance=Math.max(0,Math.min(VECTOR_CAP,vectorsLeft));
    int count=0;
    for(String tile:new LinkedHashSet<>(ahead)){
      if(tile==null || tile.isEmpty())continue;
      if(count>=25 || out.size()>=allowance)break;
      if(count<5 || allowance>=5L*expectedMinutesLeft)out.add(new Request(Kind.FLOW,tile,count<5?1:5));
      if(count<2 && allowance>=7L*expectedMinutesLeft && out.size()<allowance)
        out.add(new Request(Kind.INCIDENT_TILE,tile,1));
      count++;
    }
    if(count>0 && box!=null && !box.isEmpty() && detailsLeft>0)
      out.add(new Request(Kind.DETAILS,box,5));
    return out;
  }
  public interface Ledger {
    // Atomic durable reservation BEFORE each network attempt, shared across restarts.
    // Reject unknown usage, stale billing periods and any total exceeding cap.
    boolean reserve(boolean detail,int cap) throws IOException;
  }
  /** Single application process only. File must be provisioned from verified
   * account totals at period start or reconciliation. No implicit rollover.
   * Record: period, vector count, detail count (three big-endian ints). */
  public static final class FileLedger implements Ledger {
    private final java.nio.file.Path file;
    private final java.util.function.IntSupplier period;
    public FileLedger(java.nio.file.Path file,java.util.function.IntSupplier period){
      this.file=file;this.period=period;
    }
    public boolean reserve(boolean detail,int cap) throws IOException {
      synchronized(FileLedger.class){
        int current=period.getAsInt();
        if(current<=0 || java.nio.file.Files.size(file)!=12)return false;
        java.nio.ByteBuffer b=java.nio.ByteBuffer.wrap(java.nio.file.Files.readAllBytes(file));
        if(b.remaining()!=12 || b.getInt(0)!=current || b.getInt(4)<0 || b.getInt(8)<0)return false;
        int at=detail?8:4, used=b.getInt(at);
        if(used>=Math.min(cap,detail?DETAIL_CAP:VECTOR_CAP))return false;
        b.putInt(at,used+1);
        java.nio.file.Path tmp=java.nio.file.Files.createTempFile(file.toAbsolutePath().getParent(),"quota",".tmp");
        try{
          try(java.io.FileOutputStream out=new java.io.FileOutputStream(tmp.toFile())){
            out.write(b.array());out.getFD().sync();
          }
          java.nio.file.Files.move(tmp,file,java.nio.file.StandardCopyOption.ATOMIC_MOVE,
             java.nio.file.StandardCopyOption.REPLACE_EXISTING);
          return true;
        }finally{java.nio.file.Files.deleteIfExists(tmp);}
      }
    }
  }
  private final Ledger ledger;
  private long next, detailAt;
  private boolean stopped;
  private final Map<String,Long> due=new HashMap<>();
  public Cb6TomTomFree(Ledger ledger){this.ledger=Objects.requireNonNull(ledger);}
  // Single serial caller, use elapsedRealtime; discard stale queue on network/route changes.
  public synchronized boolean claim(Request r,long ms,int expectedMinutesLeft,int left,
      boolean enabled) {
    if(stopped || !enabled || ms<next || ms<0 || expectedMinutesLeft<1 || left<1)return false;
    boolean detail=r.kind==Kind.DETAILS;
    int cap=detail?DETAIL_CAP:VECTOR_CAP;
    String id=r.kind+"|"+r.area;
    if(detail ? ms<detailAt : ms<due.getOrDefault(id,0L))return false;
    try{if(!ledger.reserve(detail,cap))return false;}
    catch(IOException ex){stopped=true;return false;}
    next=ms+250;
    if(detail)detailAt=ms+60000L*Math.max(5L,(expectedMinutesLeft+(long)left-1)/left);
    else {
      due.values().removeIf(t->t<=ms);
      long period=Math.max(1L,(5L*expectedMinutesLeft+left-1)/left);
      due.put(id,ms+60000L*Math.max(r.minMinutes,period));
    }
    return true;
  }
  public synchronized void response(int status,long ms,long retryAfterMs){
    if(status==401 || status==403 || status==429){stopped=true;return;}
    if(status<200 || status>=300)
      next=Math.max(next,ms+Math.max(60000L,retryAfterMs));
  }
}
