package dev.meshdesk.kiwi;
import android.content.*;
import android.graphics.*;
import android.hardware.Camera;
import android.net.Uri;
import android.os.SystemClock;
import android.view.*;
import android.widget.*;
import java.io.*;
import java.util.*;
import com.google.zxing.*;
import com.google.zxing.common.HybridBinarizer;
import com.google.zxing.qrcode.QRCodeReader;

final class Finder extends FrameLayout implements SurfaceHolder.Callback {
 final Kiwi host;
 Camera camera;
 int lens;
 long last;
 boolean running;
 Finder(Kiwi k){
   super(k);host=k;setBackgroundColor(Color.BLACK);
   SurfaceView video=new SurfaceView(k);video.getHolder().addCallback(this);addView(video);
   TextView t=new TextView(k);t.setText("对准电脑上的连接二维码");t.setGravity(Gravity.CENTER);
   t.setTextSize(18);t.setTextColor(Color.WHITE);t.setBackgroundColor(0x99000000);t.setPadding(18,44,18,44);
   addView(t,new LayoutParams(-1,-2,Gravity.BOTTOM));
   TextView close=new TextView(k);close.setText("×");close.setTextSize(32);close.setGravity(Gravity.CENTER);close.setTextColor(Color.WHITE);close.setContentDescription("关闭扫码");
   android.graphics.drawable.GradientDrawable fill=new android.graphics.drawable.GradientDrawable();fill.setShape(1);fill.setColor(0x99000000);close.setBackground(fill);
   int d=(int)(getResources().getDisplayMetrics().density*52);
   LayoutParams p=new LayoutParams(d,d,Gravity.END|Gravity.TOP);p.setMargins(0,d/3,d/3,0);
   addView(close,p);close.setOnClickListener(v->host.stopScan());
 }
 public void surfaceCreated(SurfaceHolder s){
   try{
     Camera.CameraInfo info=new Camera.CameraInfo();
     for(int i=0;i<Camera.getNumberOfCameras();i++){
       Camera.getCameraInfo(i,info);
       if(info.facing==Camera.CameraInfo.CAMERA_FACING_BACK){lens=i;break;}
     }
     camera=Camera.open(lens);Camera.Parameters p=camera.getParameters();
     Camera.Size best=null;
     for(Camera.Size x:p.getSupportedPreviewSizes())if(x.width<=1920&&(best==null||x.width>best.width))best=x;
     if(best!=null)p.setPreviewSize(best.width,best.height);
     if(p.getSupportedFocusModes().contains(Camera.Parameters.FOCUS_MODE_CONTINUOUS_PICTURE))p.setFocusMode(Camera.Parameters.FOCUS_MODE_CONTINUOUS_PICTURE);
     p.setPreviewFormat(ImageFormat.NV21);camera.setParameters(p);camera.setPreviewDisplay(s);
     final Camera.Size dim=camera.getParameters().getPreviewSize();
     camera.setPreviewCallback((data,c)->{
       if(data==null||running||SystemClock.elapsedRealtime()-last<270||c!=camera)return;
       running=true;last=SystemClock.elapsedRealtime();
       host.io.execute(()->{
         try{
           String r=read(new PlanarYUVLuminanceSource(data,dim.width,dim.height,0,0,dim.width,dim.height,false));
           post(()->{if(c!=camera)return;host.stopScan();host.reply("invite",r);});
         }catch(Exception e){}finally{post(()->running=false);}
       });
     });
   }catch(Exception e){unavailable();}
 }
 void unavailable(){post(()->{if(host.finder==this){host.stopScan();host.reply("error","相机没打开。可以从相册选二维码。");}});}
 public void surfaceChanged(SurfaceHolder s,int format,int width,int height){
   if(camera==null)return;
   try{
     camera.stopPreview();Camera.CameraInfo info=new Camera.CameraInfo();Camera.getCameraInfo(lens,info);
     int rotation=host.getWindowManager().getDefaultDisplay().getRotation()*90;
     int a=info.facing==Camera.CameraInfo.CAMERA_FACING_FRONT?(360-(info.orientation+rotation)%360)%360:(info.orientation-rotation+360)%360;
     camera.setDisplayOrientation(a);
     Camera.Size d=camera.getParameters().getPreviewSize();
     float ratio=(a%180==0?d.width/(float)d.height:d.height/(float)d.width);
     int w=getWidth(),h=getHeight();
     if(w>0&&h>0){
       View v=getChildAt(0);int tw=Math.max(w,Math.round(h*ratio)),th=Math.max(h,Math.round(w/ratio));
       if(tw!=width||th!=height)v.setLayoutParams(new LayoutParams(tw,th,Gravity.CENTER));
     }
     camera.startPreview();
   }catch(Exception e){unavailable();}
 }
 void stop(){if(camera!=null){camera.setPreviewCallback(null);camera.release();camera=null;}}
 public void surfaceDestroyed(SurfaceHolder s){stop();}
 static String read(LuminanceSource src)throws Exception{
   return new QRCodeReader().decode(new BinaryBitmap(new HybridBinarizer(src)),Collections.singletonMap(DecodeHintType.TRY_HARDER,Boolean.TRUE)).getText();
 }
 static String photo(Context c,Uri uri)throws Exception{
   BitmapFactory.Options options=new BitmapFactory.Options();options.inJustDecodeBounds=true;
   try(InputStream s=c.getContentResolver().openInputStream(uri)){BitmapFactory.decodeStream(s,null,options);}
   options.inSampleSize=1;
   while(Math.max(options.outWidth,options.outHeight)/options.inSampleSize>2200)options.inSampleSize*=2;
   options.inJustDecodeBounds=false;
   try(InputStream s=c.getContentResolver().openInputStream(uri)){
     Bitmap b=BitmapFactory.decodeStream(s,null,options);if(b==null)throw new IOException();
     int w=b.getWidth(),h=b.getHeight();int[] data=new int[w*h];b.getPixels(data,0,w,0,0,w,h);b.recycle();
     return read(new RGBLuminanceSource(w,h,data));
   }
 }
}
