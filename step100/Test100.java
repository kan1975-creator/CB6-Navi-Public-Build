package app.organicmaps;
import java.util.*;
import java.nio.file.*;
class Test100 implements Cb6Refresh100.Listener {
  long now=100,version=7; int calls;
  boolean driving=true;
  public long selection(){return version;}
  public boolean navigating(){return driving;}
  public boolean rebuild(long v){if(v!=version)throw new AssertionError();calls++;return true;}
  Deque<Runnable> q=new ArrayDeque<>();
  Cb6Refresh100 bus=new Cb6Refresh100(()->now,q::add);
  void drain(){while(!q.isEmpty())q.remove().run();}
  void test(String hash) throws Exception {
    String other=String.join("",Collections.nCopies(64,"f"));
    bus.attach(this);
    bus.published(hash,120);q.remove().run();version++;drain();
    bus.published(hash,110);now=112;drain();
    bus.published(hash,140);bus.detach(this);drain();bus.attach(this);
    driving=false;bus.published(hash,150);drain();driving=true;
    if(calls!=0)throw new AssertionError();
    bus.published(other,155);bus.published(hash,160);bus.published(hash,175);drain();
    bus.published(hash,180);drain();
    if(calls!=1)throw new AssertionError();
    System.out.println("REPLAN100 "+calls+" "+hash);
  }
  public static void main(String[] args)throws Exception {
    if(args.length==1){new Test100().test(args[0]);return;}
    Path root=Paths.get("work/cb6-vh-50466133612").toRealPath();
    Set<String> names=new TreeSet<>();
    try(java.util.stream.Stream<Path> s=Files.walk(root.resolve("tiles"))){
      s.filter(p->p.toString().endsWith(".gph")).forEach(p->names.add(root.relativize(p).toString()));
    }
    if(names.size()!=414)throw new AssertionError();
    Cb6Hierarchy100.stage(root,names);
    Cb6Hierarchy100.verify(root,names);
    System.out.println("VIEW100 verified tiles="+names.size());
  }
}
