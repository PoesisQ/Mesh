import javax.imageio.ImageIO;
import java.awt.image.BufferedImage;
import java.io.File;
import java.security.MessageDigest;
import com.google.zxing.*;
import com.google.zxing.common.HybridBinarizer;
import com.google.zxing.qrcode.QRCodeReader;
public class ReadCode39{
 public static void main(String[]args)throws Exception{
  BufferedImage image=ImageIO.read(new File(args[0]));
  int w=image.getWidth(),h=image.getHeight();
  int[] data=image.getRGB(0,0,w,h,null,0,w);
  BinaryBitmap code=new BinaryBitmap(new HybridBinarizer(new RGBLuminanceSource(w,h,data)));
  String txt=new QRCodeReader().decode(code).getText();
  System.out.print(java.util.HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(txt.getBytes("UTF-8"))));
 }
}
