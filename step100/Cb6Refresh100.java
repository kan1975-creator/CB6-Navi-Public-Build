package app.organicmaps;

import java.util.function.LongSupplier;
import java.util.function.Consumer;

/** Serialize lifecycle and selection checks on the main thread.
 * Call published only after validated, atomic publication. No routing while locked. */
final class Cb6Refresh100 {
  interface Listener {
    long selection();
    boolean navigating();
    boolean rebuild(long version);
  }
  private final LongSupplier now;
  private final Consumer<Runnable> post;
  private Listener active;
  private long epoch, serial;
  private String pending,last;
  private long until;
  Cb6Refresh100(LongSupplier clock,Consumer<Runnable> dispatcher){now=clock;post=dispatcher;}
  synchronized void attach(Listener listener){active=listener;epoch++;pending=null;last=null;}
  synchronized void detach(Listener listener){if(active==listener)attach(null);}
  void published(String sha,long expires){
    final long e,s;
    synchronized(this){
      if(active==null || sha==null || !sha.matches("[a-f0-9]{64}") || expires<=now.getAsLong())return;
      if(sha.equals(pending)){until=expires;return;}
      s=++serial;
      if(sha.equals(last)){pending=null;return;}
      pending=sha;until=expires;e=epoch;
    }
    post.accept(()->stage(e,s));
  }
  private synchronized boolean valid(long e,long s){
    return active!=null && epoch==e && serial==s && pending!=null && until>now.getAsLong();
  }
  private void stage(long e,long s){
    final long version;
    synchronized(this){
      if(!valid(e,s)||!active.navigating()){if(epoch==e&&serial==s)pending=null;return;}
      version=active.selection();
    }
    post.accept(()->dispatch(e,s,version));
  }
  private void dispatch(long e,long s,long version){
    Listener l;String id;
    synchronized(this){
      if(!valid(e,s)){if(epoch==e&&serial==s)pending=null;return;}
      l=active;id=pending;pending=null;
    }
    if(l.navigating() && l.selection()==version && l.rebuild(version)){
      synchronized(this){if(epoch==e&&s==serial)last=id;}
    }
  }
}
