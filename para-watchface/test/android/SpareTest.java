package com.para.silver;
import android.graphics.*;import java.time.*;import org.junit.*;import org.junit.runner.RunWith;import org.robolectric.*;import org.robolectric.annotation.*;
/** The spare clock, drawn by Android's own code. */
@RunWith(RealTest.Runner.class) @Config(sdk=33) @GraphicsMode(GraphicsMode.Mode.NATIVE) public class SpareTest{
 static java.io.InputStream file(String n){ try{ return RuntimeEnvironment.getApplication().getAssets().open(n); }catch(java.io.IOException e){ throw new RuntimeException(e); } }
 @Test public void looks()throws Exception{ ZonedDateTime t=ZonedDateTime.of(2026,12,31,21,2,0,0,ZoneId.of("Asia/Kolkata")); String[] why={"stopped at the moving silver","IllegalStateException: shader: 0:14: S0032: no default precision defined for variable 'uMap' and a long tail of words that has to stay on the glass"}; int[] px=new int[450*450];
  for(int i=0;i<4;i++){ Bitmap b=Bitmap.createBitmap(450,450,Bitmap.Config.ARGB_8888); Spare.paint(new Canvas(b),new Dial(n->file(n)),450,450,t,i==2,i==3?null:why[i%2]); b.getPixels(px,0,450,0,0,450,450); java.awt.image.BufferedImage o=new java.awt.image.BufferedImage(450,450,1); o.setRGB(0,0,450,450,px,0,450); javax.imageio.ImageIO.write(o,"png",new java.io.File(RealTest.OUT,"spare_"+i+".png")); } RealTest.say("spare drawn"); } }
