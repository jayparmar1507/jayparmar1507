package com.para.silver;
import static org.junit.Assert.*;
import android.opengl.*;import android.service.wallpaper.WallpaperService;import androidx.wear.watchface.Renderer;import java.io.IOException;import org.junit.*;import org.junit.runner.RunWith;import org.robolectric.*;import org.robolectric.annotation.Config;
/** The guard against a face that dies at every start, and the checks before the first picture. */
@RunWith(RealTest.Runner.class) @Config(sdk=33,qualifiers="w225dp-h225dp-round-watch-xhdpi") public class StepTest{
 @Test public void diary(){ Spare.Diary d=new Spare.Diary(RuntimeEnvironment.getApplication()); assertNull(d.begin()); assertNull(d.begin()); d.at("here"); assertEquals("stopped at here",d.begin()); assertNull("and then it is tried anew",new Spare.Diary(RuntimeEnvironment.getApplication()).begin()); }
 @Test public void diaryForgives(){ for(int i=0;i<6;i++){ Spare.Diary d=new Spare.Diary(RuntimeEnvironment.getApplication()); assertNull(d.begin()); if(i%2==0) d.good(); else d.closed(true); } }
 /** twice the face died before it had lived for four seconds: the third time the plain clock comes, with the reason, and the fourth time the silver is tried again */
 @Test public void diesAtEveryStart()throws Exception{ for(int i=0;i<2;i++){ Spare.Diary d=new Spare.Diary(RuntimeEnvironment.getApplication()); assertNull(d.begin()); d.at("the first picture"); }
  android.view.SurfaceHolder h=RealTest.holder(); WallpaperService.Engine e=RealTest.start("third",h); Renderer r=RealTest.renderer(e); assertTrue(""+r,r instanceof Spare.Plain); assertEquals("stopped at the first picture",RealTest.FaceField.of(r,"why")); RealTest.end(e,h); h=RealTest.holder(); e=RealTest.start("fourth",h); assertNotNull("the silver again",RealTest.painter(e)); RealTest.say("crash guard: plain clock at the third start, silver at the fourth"); RealTest.end(e,h); }
 @Test public void probe(){ EGL14.RULE=RealTest.RULE; assertNull(Spare.trouble()); EGL14.BREAK="chip"; try{ assertNotNull(Spare.trouble()); }finally{ EGL14.BREAK=""; } }
 @Test public void oldChip()throws Exception{ RealTest.broken("chip"); }
 /** the shrunk class no longer says that opening a file may fail, so the compiler has to be led round that */
 @SuppressWarnings("unchecked") private static <E extends Throwable> java.io.InputStream lose(Throwable t)throws E{ throw (E)t; }
 @Test public void missingFile()throws Exception{ assertEquals("IOException: gone",new LiveFace.Works(n->StepTest.<RuntimeException>lose(new IOException("gone"))).why); EGL14.RULE=RealTest.RULE; EGLDisplay d=EGL14.eglGetDisplay(0); int[] v=new int[2]; EGLConfig[] c=new EGLConfig[1]; EGL14.eglInitialize(d,v,0,v,1); EGL14.eglChooseConfig(d,Spare.COLOURS,0,c,0,1,v,0); EGLSurface o=EGL14.eglCreatePbufferSurface(d,c[0],Spare.DOT,0); EGL14.eglMakeCurrent(d,o,o,EGL14.eglCreateContext(d,c[0],EGL14.EGL_NO_CONTEXT,Spare.THREE,0));
  String cut=new LiveFace.Works(n->new java.io.ByteArrayInputStream(new byte[5])).why; RealTest.say("a file cut short: "+cut); assertNotNull(cut); EGL14.eglMakeCurrent(d,EGL14.EGL_NO_SURFACE,EGL14.EGL_NO_SURFACE,EGL14.EGL_NO_CONTEXT); } }
