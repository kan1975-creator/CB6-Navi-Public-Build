package app.organicmaps;

import org.json.*;
import java.nio.charset.StandardCharsets;

final class Cb6Incident97 {
  static String summary(byte[] data)throws JSONException {
    JSONArray a=new JSONObject(new String(data,StandardCharsets.UTF_8)).getJSONArray("incidents");
    String[] names={"roadClosed","laneClosed","accident","roadWorks","jam"};
    String[] labels={"通行止め","車線規制","事故","工事","渋滞","その他"};
    int[] counts=new int[labels.length];
    for(int i=0;i<a.length();i++){
      String category=a.getJSONObject(i).getJSONObject("properties").getString("iconCategory");
      int j=0;
      while(j<names.length&&!names[j].equals(category))j++;
      counts[j]++;
    }
    StringBuilder s=new StringBuilder("TomTom 周辺の交通情報");
    if(a.length()==0)s.append("　該当情報なし");
    for(int i=0;i<counts.length;i++)if(counts[i]!=0)s.append("　").append(labels[i]).append(counts[i]).append("件");
    return s.toString();
  }
}
