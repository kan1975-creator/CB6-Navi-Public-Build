package app.organicmaps;
import java.nio.file.*;
import java.util.*;
import static app.organicmaps.Cb6TomTomFree.*;
class TestFree {
  static void ok(boolean b){if(!b)throw new AssertionError();}
  public static void main(String[] args)throws Exception{
    List<String> tiles=new ArrayList<>();
    for(int i=0;i<25;i++)tiles.add("tile"+i);
    tiles.add(0,"tile0");
    for(int i=0;i<4;i++)ok(plan(tiles,"box",i!=0,i!=1,i!=2,i!=3,1000,5,60).isEmpty());
    List<Request> q=plan(tiles,"box",true,true,true,true,180000,2250,3720);
    ok(q.size()==28);
    Path p=Paths.get("test-counts");
    Files.write(p,java.nio.ByteBuffer.allocate(12).putInt(1).putInt(179999).putInt(2249).array());
    FileLedger ledger=new FileLedger(p,()->1);
    ok(!new FileLedger(p,()->2).reserve(true,DETAIL_CAP));
    ok(ledger.reserve(false,VECTOR_CAP)&&ledger.reserve(true,DETAIL_CAP));
    ok(!new FileLedger(p,()->1).reserve(true,DETAIL_CAP)&&!ledger.reserve(false,VECTOR_CAP));
    for(int status:new int[]{401,403,429}){
      Cb6TomTomFree c=new Cb6TomTomFree((d,k)->true);
      c.response(status,0,0);ok(!c.claim(q.get(0),100000,10,10,true));
    }
    int[] uses={0,0};
    Cb6TomTomFree c=new Cb6TomTomFree((d,k)->++uses[d?1:0]<=k);
    for(int i=0;i<3720;i++){
      int j=0;
      for(Request r:q){
        long ms=i*60000L+(j++)*250L;
        c.claim(r,ms,3720-i,r.kind==Kind.DETAILS?2250-uses[1]:180000-uses[0],true);
        ok(!c.claim(r,ms+1,10,100,true));
      }
    }
    ok(uses[0]==40920 && uses[1]==744);
    System.out.println("PASS fixed 25 tiles 31x2h vectors="+uses[0]+" details="+uses[1]);
  }
}
