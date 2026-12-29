package app.organicmaps;

import java.util.*;
import vector_tile.VectorTile.Tile;
import app.organicmaps.Cb6TomTomFree.Kind;

/** Worker writes, UI reads. Keep labels only, never tile buffers or road geometry. */
public final class Cb6Panel98 implements Cb6Orbis97.Display {
  private static final String[] TAGS={"roadClosed","laneClosed","accident","roadWorks","jam"};
  private static final String[] JA={"通行止め","車線規制","事故","工事","渋滞","速度低下"};
  private static final class Item {
    final long expires;
    final int flags;
    Item(long end,int f){expires=end;flags=f;}
  }
  private final Map<String,Item> items=new LinkedHashMap<>();
  private long generation=-1,detailEnd;
  private String details;

  private static int flags(byte[] pbf){
    if(pbf.length==0||pbf.length>2097152)throw new IllegalArgumentException();
    int result=0;
    try{
      for(Tile.Layer layer:Tile.parseFrom(pbf).getLayersList()){
        for(Tile.Feature f:layer.getFeaturesList()){
          if(f.getGeometryCount()==0)continue;
          if((f.getTagsCount()&1)!=0)throw new IllegalArgumentException();
          for(int i=0;i<f.getTagsCount();i+=2){
            String k=layer.getKeys(f.getTags(i));
            Tile.Value v=layer.getValues(f.getTags(i+1));
            if(k.equals("road_closure")&&v.getBoolValue())result|=1;
            if(k.equals("relative_speed")){
              double speed=v.hasDoubleValue()?v.getDoubleValue():v.hasFloatValue()?v.getFloatValue():Double.NaN;
              if(speed>=0&&speed<0.8)result|=32;
            }
            if(k.startsWith("icon_category_")&&v.hasStringValue())
              for(int j=0;j<TAGS.length;j++)if(TAGS[j].equals(v.getStringValue()))result|=1<<j;
          }
        }
      }
    }catch(java.io.IOException|IndexOutOfBoundsException e){throw new IllegalArgumentException("Invalid vector tile");}
    return result;
  }
  private boolean accept(long g){
    if(g<generation)return false;
    if(g!=generation){clear();generation=g;}
    return true;
  }
  public synchronized void tile(Kind kind,String xyz,byte[] bytes,long g,long end){
    if(!accept(g))return;
    int mask=flags(bytes);
    String key=kind+"|"+xyz;
    items.remove(key);
    if(items.size()>=27)items.remove(items.keySet().iterator().next());
    items.put(key,new Item(end,mask));
  }
  public synchronized void incidents(String text,long g,long end){
    if(accept(g)){details=text;detailEnd=end;}
  }
  public synchronized void expire(long now){
    items.values().removeIf(t->now>=t.expires);
    if(now>=detailEnd)details=null;
  }
  public synchronized void clear(){items.clear();details=null;detailEnd=0;}
  public synchronized String render(long now,long g,boolean active){
    if(!active||!accept(g)){clear();return "";}
    expire(now);
    int mask=0;
    for(Item t:items.values())mask|=t.flags;
    if(mask==0&&details==null)return "";
    StringBuilder b=new StringBuilder("模擬交通情報");
    if(mask!=0){
      b.append("　周辺");
      for(int i=0;i<JA.length;i++)if((mask&(1<<i))!=0)b.append("　").append(JA[i]);
    }
    if(details!=null)b.append("\n").append(details);
    return b.toString();
  }
}
