package app.organicmaps;

import java.io.*;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import java.util.zip.*;

final class Cb6Runtime {
  static final String ARCHIVE="CB6_ARM64_Runtime_50466133612.zip";
  private static final String SHA="22d8ac2b4e4800f91540165645befe25e18c07a52452f7a21af62d4c89c63c05";
  private static final String MANIFEST="536f103d442544ecc46e9888130446689c019adf075ddad9ae106d07c144f66f";
  private static File ready;
  static String hash(File file)throws Exception {
    MessageDigest md=MessageDigest.getInstance("SHA-256");
    try(InputStream in=new FileInputStream(file)){
      byte[] buf=new byte[65536];
      for(int n;(n=in.read(buf))!=-1;)md.update(buf,0,n);
    }
    return String.format(Locale.ROOT,"%064x",new java.math.BigInteger(1,md.digest()));
  }
  static void verify(File dir,String expected,int count)throws Exception {
    File list=new File(dir,"SHA256SUMS");
    if(!expected.equals(hash(list)))throw new IOException("Untrusted manifest");
    Set<String> seen=new HashSet<>();
    for(String row:Files.readAllLines(list.toPath())){
      if(row.length()<67)throw new IOException("Missing digest");
      String name=row.substring(66);
      File f=new File(dir,name);
      if(!seen.add(name)||!f.getCanonicalPath().startsWith(dir.getCanonicalPath()+"/")
          ||!row.substring(0,64).equals(hash(f)))throw new IOException("Invalid runtime file");
    }
    if(seen.size()!=count)throw new IOException("Incomplete manifest");
  }
  private static void discard(File f){
    File[] files=f.listFiles();
    if(files!=null)for(File c:files)discard(c);
    f.delete();
  }
  static void install(File dir,File source,String digest,String manifest,int count)throws Exception {
    if(dir.exists() || !digest.equals(hash(source)))throw new IOException("Unexpected runtime archive");
    File tmp=Files.createTempDirectory(dir.getParentFile().toPath(),"cb6-vh-stage").toFile();
    try(ZipFile z=new ZipFile(source)){
      String prefix=dir.getName()+"/";
      Enumeration<? extends ZipEntry> entries=z.entries();
      while(entries.hasMoreElements()){
        ZipEntry e=entries.nextElement();
        if(!e.getName().startsWith(prefix))throw new IOException("Wrong archive root");
        if(e.getName().equals(prefix))continue;
        File f=new File(tmp,e.getName().substring(prefix.length()));
        if(!f.getCanonicalPath().startsWith(tmp.getCanonicalPath()+"/"))throw new IOException("Invalid path");
        if(e.isDirectory())Files.createDirectories(f.toPath());
        else{
          Files.createDirectories(f.getParentFile().toPath());
          try(InputStream in=z.getInputStream(e)){Files.copy(in,f.toPath());}
        }
      }
      verify(tmp,manifest,count);
      Files.move(tmp.toPath(),dir.toPath(),StandardCopyOption.ATOMIC_MOVE);
    }finally{if(tmp.exists())discard(tmp);}
  }
  static synchronized void prepare(File dir)throws Exception {
    if(dir.equals(ready))return;
    if(dir.exists())verify(dir,MANIFEST,419);
    else install(dir,new File(dir.getParentFile(),ARCHIVE),SHA,MANIFEST,419);
    ready=dir;
  }
}
