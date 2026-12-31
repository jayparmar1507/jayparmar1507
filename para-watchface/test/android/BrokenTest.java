package com.para.silver;
import android.graphics.Bitmap;import android.opengl.GLUtils;import org.junit.*;import org.junit.runner.RunWith;import org.lwjgl.opengles.GLES30;import org.robolectric.annotation.*;
/** Graphics that do not work, with the spare clock drawn by Android's own code. */
@RunWith(RealTest.Runner.class) @Config(sdk=33,qualifiers="w225dp-h225dp-round-watch-xhdpi",shadows={BrokenTest.Up.class,BrokenTest.Valid.class}) @GraphicsMode(GraphicsMode.Mode.NATIVE) public class BrokenTest{
 @Implements(android.view.Surface.class) public static class Valid{ @Implementation protected boolean isValid(){ return true; } }
 @Implements(GLUtils.class) public static class Up{ @Implementation protected static void texImage2D(int t,int l,Bitmap b,int border){ int w=b.getWidth(),h=b.getHeight(); int[] p=new int[w*h]; b.getPixels(p,0,w,0,0,w,h); java.nio.ByteBuffer d=java.nio.ByteBuffer.allocateDirect(w*h*4); for(int c:p) d.put((byte)(c>>16)).put((byte)(c>>8)).put((byte)c).put((byte)(c>>24)); d.flip(); GLES30.glTexImage2D(t,l,GLES30.GL_RGBA,w,h,0,GLES30.GL_RGBA,GLES30.GL_UNSIGNED_BYTE,d); } }
 @Test public void programs()throws Exception{ RealTest.broken("shader"); }
 @Test public void drawingIntoPictures()throws Exception{ RealTest.broken("frames"); }
}
