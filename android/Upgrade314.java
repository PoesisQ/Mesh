package dev.meshdesk.kiwi;
import android.app.*;
import android.content.*;
import android.content.pm.*;
import android.net.Uri;
import android.os.*;
import android.provider.Settings;
import android.util.Base64;
import java.io.*;
import java.lang.ref.WeakReference;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.security.*;
import java.security.spec.X509EncodedKeySpec;
import java.util.concurrent.*;
import org.json.JSONObject;

/** Only the signed Mesh release for the installed application can be staged. */
public final class Upgrade314 {
 static WeakReference<Upgrade314> current=new WeakReference<>(null);
 final Kiwi host;
 final SharedPreferences prefs;
 final ExecutorService io=Executors.newSingleThreadExecutor();
 volatile boolean working,backFromSettings;
 volatile String base="",phase="idle",version="",note="",digest="";
 volatile long size,received,last;
 volatile int code;
 File apk;
 Upgrade314(Kiwi a){
  host=a;current=new WeakReference<>(this);
  prefs=a.getSharedPreferences("mesh-update",Context.MODE_PRIVATE);
  apk=new File(a.getCacheDir(),"Mesh-update.apk");
  apk.delete();
 }
 void close(){if(current.get()==this)current.clear();io.shutdown();}
 static long code(PackageInfo p){return Build.VERSION.SDK_INT>=28?p.getLongVersionCode():p.versionCode;}
 PackageInfo installed()throws Exception{return host.getPackageManager().getPackageInfo(host.getPackageName(),PackageManager.GET_SIGNATURES);}
 static byte[] bytes(InputStream source,int max)throws IOException{
  try(InputStream s=source;ByteArrayOutputStream buf=new ByteArrayOutputStream()){
   byte[] part=new byte[4096];int n;
   while((n=s.read(part))!=-1){if(buf.size()+n>max)throw new IOException("size");buf.write(part,0,n);}
   return buf.toByteArray();
  }
 }
 HttpURLConnection open(String path)throws Exception{
  for(int attempt=0;;attempt++){
   HttpURLConnection h=(HttpURLConnection)new URL(base+"/"+path).openConnection();
   h.setInstanceFollowRedirects(false);h.setUseCaches(false);h.setConnectTimeout(12000);h.setReadTimeout(25000);
   h.setRequestProperty("Accept-Encoding","identity");
   int status=0;
   try{
    status=h.getResponseCode();
    if(status==200)return h;
    throw new IOException("status");
   }catch(IOException e){
    h.disconnect();
    if(attempt>=2||host.isDestroyed()||(status>0&&status<500&&status!=408&&status!=429))throw e;
    Thread.sleep(attempt==0?800:2000);
   }
  }
 }
 void send(){
  try{
   JSONObject result=new JSONObject().put("phase",phase).put("current",installed().versionName)
      .put("auto",prefs.getBoolean("auto",true)).put("last",last).put("received",received);
   if(!version.isEmpty())result.put("release",new JSONObject().put("version",version).put("note",note).put("size",size));
   host.reply("release314",result.toString());
  }catch(Exception ignored){}
 }
 void set(String state){phase=state;send();}
 void message(String operation,String value){
  if(operation.equals("channel")){
   if(!working&&value.matches("https://[a-zA-Z0-9.-]+(:[0-9]+)?/install/[0-9a-f]{64}"))base=value;
  }else if(operation.equals("auto"))prefs.edit().putBoolean("auto",value.equals("on")).apply();
  else if(!working&&operation.equals("check")){
   if(base.isEmpty()){set("unconfigured");return;}
   working=true;version="";received=0;set("checking");
   io.execute(()->{
    try{verifyRelease();}
    catch(IOException e){phase="offline";}
    catch(Exception e){phase="invalid";}
    finally{working=false;send();}
   });return;
  }else if(!working&&operation.equals("install")&&version.equals(value)&&!version.isEmpty()
    &&(phase.equals("available")||phase.equals("retry")||phase.equals("permission")||phase.equals("space"))){
   if(!host.getPackageManager().canRequestPackageInstalls()){
    set("permission");backFromSettings=true;
    try{host.startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,Uri.parse("package:"+host.getPackageName())));}
    catch(Exception e){backFromSettings=false;host.tell("请在系统设置中允许 Mesh 安装应用");}
    return;
   }
   download();return;
  }
  send();
 }
 void resume(){
  if(!backFromSettings)return;
  backFromSettings=false;
  if(host.getPackageManager().canRequestPackageInstalls())download();
  else set("permission");
 }
 void verifyRelease()throws Exception{
  HttpURLConnection conn=open("stable314.bin");
  JSONObject envelope;
  try{envelope=new JSONObject(new String(bytes(conn.getInputStream(),16384),StandardCharsets.UTF_8));}finally{conn.disconnect();}
  byte[] raw=Base64.decode(envelope.getString("payload"),Base64.DEFAULT);
  byte[] pub=Base64.decode(bytes(host.getAssets().open("mesh-release.pub"),4096),Base64.DEFAULT);
  java.security.Signature sig=java.security.Signature.getInstance("SHA256withRSA");
  sig.initVerify(KeyFactory.getInstance("RSA").generatePublic(new X509EncodedKeySpec(pub)));sig.update(raw);
  if(!sig.verify(Base64.decode(envelope.getString("signature"),Base64.DEFAULT)))throw new SecurityException();
  JSONObject release=new JSONObject(new String(raw,StandardCharsets.UTF_8)),pkg=release.getJSONObject("android");
  String v=release.getString("version");
  if(!v.matches("[0-9]{1,4}(\\.[0-9]{1,4}){2}")||release.getInt("format")!=1)throw new SecurityException();
  code=pkg.getInt("code");digest=pkg.getString("sha256");size=pkg.getLong("size");
  if(code<=0||size<=0||size>24*1024*1024||!digest.matches("[0-9a-f]{64}"))throw new SecurityException();
  last=System.currentTimeMillis()/1000;note=release.optString("note","");version=v;
  phase=code>code(installed())?"available":"current";
 }
 void download(){
  if(working||host.saving)return;
  working=true;received=0;set("downloading");
  io.execute(()->{
   try{
    if(host.getCacheDir().getUsableSpace()<3*size){set("space");return;}
    HttpURLConnection h=open("Mesh-"+version+".apk");
    MessageDigest sha=MessageDigest.getInstance("SHA-256");
    try(InputStream in=h.getInputStream();FileOutputStream out=new FileOutputStream(apk)){
     byte[] b=new byte[65536];int n;long shown=0;
     while((n=in.read(b))!=-1){
      received+=n;if(received>size)throw new SecurityException();
      out.write(b,0,n);sha.update(b,0,n);
      if(received-shown>256*1024){shown=received;send();}
     }
    }finally{h.disconnect();}
    set("verifying");
    StringBuilder actual=new StringBuilder();for(byte x:sha.digest())actual.append(String.format(java.util.Locale.ROOT,"%02x",x&255));
    if(received!=size||!digest.equals(actual.toString()))throw new SecurityException();
    PackageInfo src=host.getPackageManager().getPackageArchiveInfo(apk.getAbsolutePath(),PackageManager.GET_SIGNATURES),own=installed();
    if(src==null||!own.packageName.equals(src.packageName)||!version.equals(src.versionName)||code(src)!=code||code<=code(own)
       ||src.signatures==null||src.signatures.length==0||!java.util.Arrays.equals(own.signatures,src.signatures))throw new SecurityException();
    if(host.isDestroyed()||host.paused){set("retry");return;}
    install();
   }catch(SecurityException e){set("invalid");}catch(Exception e){set("retry");}
   finally{apk.delete();working=false;}
  });
 }
 void install()throws Exception{
  PackageInstaller pi=host.getPackageManager().getPackageInstaller();
  PackageInstaller.SessionParams params=new PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL);
  params.setAppPackageName(host.getPackageName());params.setSize(size);
  if(Build.VERSION.SDK_INT>=31)params.setRequireUserAction(PackageInstaller.SessionParams.USER_ACTION_NOT_REQUIRED);
  int id=pi.createSession(params);
  boolean committed=false;
  try(PackageInstaller.Session session=pi.openSession(id)){
   try(InputStream in=new FileInputStream(apk);OutputStream out=session.openWrite("base.apk",0,size)){
    byte[] buf=new byte[65536];int n;while((n=in.read(buf))!=-1)out.write(buf,0,n);session.fsync(out);
   }
   Intent done=new Intent(host,Result.class).setAction(host.getPackageName()+".UPDATE");
   PendingIntent result=PendingIntent.getBroadcast(host,id,done,PendingIntent.FLAG_UPDATE_CURRENT|(Build.VERSION.SDK_INT>=31?PendingIntent.FLAG_MUTABLE:0));
   set("switching");session.commit(result.getIntentSender());committed=true;
  }finally{if(!committed)pi.abandonSession(id);}
 }
 public static final class Result extends BroadcastReceiver{
  public void onReceive(Context context,Intent intent){
   if(!(context.getPackageName()+".UPDATE").equals(intent.getAction()))return;
   Upgrade314 instance=current.get();
   int status=intent.getIntExtra(PackageInstaller.EXTRA_STATUS,PackageInstaller.STATUS_FAILURE);
   if(status==PackageInstaller.STATUS_PENDING_USER_ACTION){
    Intent next=intent.getParcelableExtra(Intent.EXTRA_INTENT);
    try{if(next!=null&&instance!=null&&!instance.host.isDestroyed()){instance.host.startActivity(next);return;}}catch(Exception ignored){}
   }
   if(instance!=null)instance.set(status==PackageInstaller.STATUS_SUCCESS?"current":"retry");
  }
 }
}
