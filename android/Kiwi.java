package dev.meshdesk.kiwi;
import android.app.Activity;
import android.content.*;
import android.content.pm.PackageManager;
import android.graphics.*;
import android.net.Uri;
import android.os.*;
import android.view.*;
import android.webkit.*;
import android.widget.*;
import org.json.JSONObject;
import java.io.*;
import java.util.*;
import java.util.concurrent.*;

public final class Kiwi extends Activity {
 static final String SITE="https://appassets.androidplatform.net";
 static final int PHOTO=81, FILES=82, SAVE=83, CAMERA=84;
 FrameLayout root;
 WebView web;Upgrade314 updates;
 WebMessagePort port;
 Finder finder;
 ValueCallback<Uri[]> files;
 ExecutorService io=Executors.newSingleThreadExecutor();
 OutputStream sink;
 volatile boolean saving;boolean paused;
 String color="#f8f9fc";
 public void onCreate(Bundle b){
   super.onCreate(b);
   root=new FrameLayout(this);web=new WebView(this);
   if(Build.VERSION.SDK_INT>=30){
     getWindow().setDecorFitsSystemWindows(false);
     root.setOnApplyWindowInsetsListener((v,i)->{
       Insets t=i.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout()|WindowInsets.Type.ime());
       v.setPadding(t.left,t.top,t.right,t.bottom);
       return WindowInsets.CONSUMED;
     });
   }
   root.addView(web);setContentView(root);tone(!getResources().getBoolean(R.bool.light));
   if(Build.VERSION.SDK_INT>=33)getOnBackInvokedDispatcher().registerOnBackInvokedCallback(0,()->back());
   WebSettings s=web.getSettings();
   s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);s.setAllowFileAccess(false);s.setAllowContentAccess(false);
   s.setAllowFileAccessFromFileURLs(false);s.setAllowUniversalAccessFromFileURLs(false);
   // The network policy limits unencrypted traffic to the USB loopback relay.
   s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
   web.setWebViewClient(new WebViewClient(){
     public boolean shouldOverrideUrlLoading(WebView w,WebResourceRequest r){
       Uri u=r.getUrl();
       if(!r.isForMainFrame()&&u.toString().equals(SITE+"/viewer398.html"))return false;
       if(u.toString().equals(SITE+"/")&&r.isForMainFrame())return false;
       if(r.isForMainFrame()&&r.hasGesture()&&"https".equals(u.getScheme()))
         try{startActivity(new Intent(Intent.ACTION_VIEW,u).addCategory(Intent.CATEGORY_BROWSABLE));}catch(Exception e){tell("无法打开链接");}
       return true;
     }
     public WebResourceResponse shouldInterceptRequest(WebView w,WebResourceRequest r){
       String u=r.getUrl().toString();
       if(u.startsWith(SITE+"/")&&r.getMethod().equals("GET")){
         String f=u.substring(SITE.length()+1);
         if(f.isEmpty())f="index.html";
         if(f.matches("[A-Za-z0-9-]+\\.(js|css|html|txt|webmanifest|woff2|svg|png)")){
           String ext=f.substring(f.lastIndexOf('.')+1);
           String mime=ext.equals("js")?"application/javascript":ext.equals("woff2")?"font/woff2":ext.equals("png")?"image/png":ext.equals("svg")?"image/svg+xml":ext.equals("webmanifest")?"application/manifest+json":"text/"+(ext.equals("txt")?"plain":ext);
           Map<String,String> headers=new HashMap<>();
           headers.put("Cache-Control","no-store");headers.put("Referrer-Policy","no-referrer");
           headers.put("Content-Security-Policy","default-src 'self'; font-src 'self' blob: data:; object-src 'none'; base-uri 'none'; form-action 'none'; frame-src 'self'; connect-src 'self' wss: ws://127.0.0.1:* blob:; img-src 'self' blob: data:; media-src 'self' blob:; style-src 'self' 'unsafe-inline'");
           if(f.equals("viewer398.html"))headers.put("Content-Security-Policy","default-src 'none'; sandbox allow-scripts; frame-ancestors 'self'; base-uri 'none'; form-action 'none'; connect-src 'none'; frame-src 'none'; object-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; media-src data: blob:; font-src data:");
           try{return new WebResourceResponse(mime,"utf-8",200,"OK",headers,getAssets().open(f));}catch(IOException e){}
         }
       }
       return new WebResourceResponse("text/plain","utf-8",404,"Not found",new HashMap<>(),new ByteArrayInputStream(new byte[0]));
     }
     public void onPageStarted(WebView w,String url,Bitmap b){if(port!=null){port.close();port=null;}}
     public void onPageFinished(WebView w,String url){
       if(port!=null||!(SITE+"/").equals(w.getUrl()))return;
       WebMessagePort[] pair=w.createWebMessageChannel();
       port=pair[0];port.setWebMessageCallback(new WebMessagePort.WebMessageCallback(){
         public void onMessage(WebMessagePort p,WebMessage m){
           if(p!=port||!(SITE+"/").equals(w.getUrl()))return;
           try{command(new JSONObject(m.getData()));}catch(Exception e){reply("error","操作没有完成，请重试");}
         }
       });
       w.postWebMessage(new WebMessage("kiwi39",new WebMessagePort[]{pair[1]}),Uri.parse(SITE));
     }
   });
   web.setWebChromeClient(new WebChromeClient(){
     public boolean onShowFileChooser(WebView w,ValueCallback<Uri[]> cb,FileChooserParams params){
       if(files!=null)files.onReceiveValue(null);files=cb;
       try{startActivityForResult(doc("*/*").putExtra(Intent.EXTRA_ALLOW_MULTIPLE,params.getMode()==FileChooserParams.MODE_OPEN_MULTIPLE),FILES);}
       catch(Exception e){files=null;cb.onReceiveValue(null);}return true;
     }
   });
   updates=new Upgrade314(this);web.loadUrl(SITE+"/");
 }
 Intent doc(String mime){return new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType(mime);}
 void tone(boolean dark){
   color=dark?"#14151a":"#f8f9fc";int c=Color.parseColor(color);
   root.setBackgroundColor(c);web.setBackgroundColor(c);
   if(Build.VERSION.SDK_INT>=30){
     WindowInsetsController ctrl=getWindow().getInsetsController();
     int flags=WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS|WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS;
     if(ctrl!=null)ctrl.setSystemBarsAppearance(dark?0:flags,flags);
   }else{
     getWindow().getDecorView().setSystemUiVisibility(dark?0:View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR|View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR);
     getWindow().setNavigationBarColor(c);getWindow().setStatusBarColor(c);
   }
 }
 void tell(String s){Toast.makeText(this,s,Toast.LENGTH_SHORT).show();}
 void reply(String op,String data){
   runOnUiThread(()->{if(port!=null&&!isDestroyed())try{port.postMessage(new WebMessage(new JSONObject().put("op",op).put("data",data).toString()));}catch(Exception e){}});
 }
 void command(JSONObject m)throws Exception{
   String data=m.optString("data");
   switch(m.optString("op")){
     case "release314":
       JSONObject request=new JSONObject(data);
       updates.message(request.optString("cmd"),request.optString("value"));break;
     case "tone":tone("dark".equals(data));break;
     case "scan":
       if(checkSelfPermission(android.Manifest.permission.CAMERA)==PackageManager.PERMISSION_GRANTED)scan();
       else requestPermissions(new String[]{android.Manifest.permission.CAMERA},CAMERA);
       break;
     case "photo":startActivityForResult(doc("image/*"),PHOTO);break;
     case "exit":moveTaskToBack(true);break;
     case "save":
       if(saving)break;
       String ext=data.substring(data.lastIndexOf('.')+1).toLowerCase(Locale.ROOT);
       String mime=MimeTypeMap.getSingleton().getMimeTypeFromExtension(ext);
       if(ext.equals("md"))mime="text/markdown";
       startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType(mime==null?"application/octet-stream":mime).putExtra(Intent.EXTRA_TITLE,data.replaceAll("[\\\\/\\p{Cntrl}]","_")),SAVE);
       saving=true;break;
     case "chunk":case "finish":case "abort":
       if(!saving||data.length()>100000)return;
       String action=m.optString("op");
       io.execute(()->{
         try{
           if(sink==null)throw new IOException();
           if(action.equals("chunk")){sink.write(android.util.Base64.decode(data,android.util.Base64.NO_WRAP));reply("ack","");}
           else {sink.close();sink=null;saving=false;reply(action.equals("finish")?"saved":"cancel","");}
         }catch(Exception e){saveFailed();}
       });break;
   }
 }
 void saveFailed(){
   try{if(sink!=null)sink.close();}catch(Exception e){}
   sink=null;saving=false;reply("saveError","保存失败，请检查剩余空间");
 }
 void scan(){if(finder==null&&!paused){finder=new Finder(this);root.addView(finder);}}
 void stopScan(){if(finder!=null){finder.stop();root.removeView(finder);finder=null;}}
 public void onRequestPermissionsResult(int code,String[] p,int[] r){
   super.onRequestPermissionsResult(code,p,r);
   if(code==CAMERA){if(r.length>0&&r[0]==PackageManager.PERMISSION_GRANTED){root.post(()->{if(paused)resumeCamera=true;else scan();});}
   else reply("error","没有相机权限。可以从相册选二维码，或粘贴邀请。");}
 }
 boolean resumeCamera;
 static boolean content(Uri uri){return uri!=null&&"content".equals(uri.getScheme());}
 protected void onActivityResult(int code,int result,Intent intent){
   super.onActivityResult(code,result,intent);
   Uri u=result==RESULT_OK&&intent!=null?intent.getData():null;
   if(code==FILES&&files!=null){
     ArrayList<Uri> list=new ArrayList<>();
     if(content(u))list.add(u);
     else if(result==RESULT_OK&&intent!=null&&intent.getClipData()!=null){
       ClipData d=intent.getClipData();
       for(int i=0;i<d.getItemCount();i++){Uri f=d.getItemAt(i).getUri();if(content(f))list.add(f);}
     }
     files.onReceiveValue(list.isEmpty()?null:list.toArray(new Uri[0]));files=null;
   }
   if(code==SAVE){
     if(!content(u)){saving=false;reply("cancel","");return;}
     io.execute(()->{try{sink=getContentResolver().openOutputStream(u,"wt");if(sink==null)throw new IOException();reply("ack","");}catch(Exception e){saveFailed();}});
   }
   if(code==PHOTO&&content(u))io.execute(()->{
     try{reply("invite",Finder.photo(this,u));}catch(Exception e){reply("error","没认出二维码。试试只截取二维码附近。");}
   });
 }
 void back(){if(finder!=null)stopScan();else if(port!=null)reply("back","");else moveTaskToBack(true);}
 public void onBackPressed(){back();}
 public void onWindowFocusChanged(boolean focus){super.onWindowFocusChanged(focus);if(focus&&root!=null)tone(color.equals("#14151a"));}
 protected void onPause(){paused=true;stopScan();web.onPause();super.onPause();}
 protected void onResume(){super.onResume();paused=false;web.onResume();if(updates!=null)updates.resume();if(resumeCamera){resumeCamera=false;scan();}}
 protected void onDestroy(){
   stopScan();if(port!=null)port.close();port=null;
   if(updates!=null)updates.close();root.removeView(web);web.destroy();io.execute(()->{try{if(sink!=null)sink.close();}catch(Exception e){}});io.shutdown();super.onDestroy();
 }
}
