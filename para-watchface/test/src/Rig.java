package com.para.silver;
import java.io.*;import java.nio.*;import java.awt.image.BufferedImage;import java.util.*;import javax.imageio.ImageIO;import org.lwjgl.egl.*;import org.lwjgl.opengles.*;import org.lwjgl.system.*;
/** Runs the real drawing code of the watch on a software graphics chip. */
public class Rig{ static final String A=System.getenv("APP")+"/assets/"; final int N; final Scene scene; long local=java.time.LocalDateTime.of(2026,12,31,10,8,32).toEpochSecond(java.time.ZoneOffset.UTC)*1000; double right,top;
 /** A drawing context and nothing else. */
 static void bare(int n)throws Exception{ long d=EGL10.eglGetDisplay(0L); int[] a=new int[1],b=new int[1]; if(!EGL10.eglInitialize(d,a,b)) throw new Exception("egl "+EGL10.eglGetError()); EGL.createDisplayCapabilities(d,a[0],b[0]); EGL12.eglBindAPI(EGL12.EGL_OPENGL_ES_API);
  try(MemoryStack s=MemoryStack.stackPush()){ org.lwjgl.PointerBuffer c=s.mallocPointer(1); IntBuffer k=s.mallocInt(1); EGL10.eglChooseConfig(d,s.ints(EGL10.EGL_SURFACE_TYPE,EGL10.EGL_PBUFFER_BIT,EGL12.EGL_RENDERABLE_TYPE,EGL15.EGL_OPENGL_ES3_BIT,EGL10.EGL_RED_SIZE,8,EGL10.EGL_GREEN_SIZE,8,EGL10.EGL_BLUE_SIZE,8,EGL10.EGL_NONE),c,k); long x=EGL10.eglCreateContext(d,c.get(0),0,s.ints(EGL13.EGL_CONTEXT_CLIENT_VERSION,3,EGL10.EGL_NONE)); long f=EGL10.eglCreatePbufferSurface(d,c.get(0),s.ints(EGL10.EGL_WIDTH,n,EGL10.EGL_HEIGHT,n,EGL10.EGL_NONE)); if(!EGL10.eglMakeCurrent(d,f,f,x)) throw new Exception("current "+EGL10.eglGetError()); }
  GLES.createCapabilities(); }
 Rig(int n)throws Exception{ N=n; bare(n); Kit k=new Kit(q->new FileInputStream(A+q)); k.load(); scene=new Scene(k); scene.attach(); scene.size(n,n); int e=GLES30.glGetError(); if(e!=0) throw new Exception("gl "+e); }
 void run(double sec,double fps){ for(int i=0;i<Math.round(sec*fps);i++) step(1/fps); }
 void step(double dt){ scene.draw(dt,local,right,top); local+=Math.round(dt*1000); }
 BufferedImage shot(){ GLES30.glFinish(); ByteBuffer b=MemoryUtil.memAlloc(N*N*4); GLES30.glReadPixels(0,0,N,N,GLES30.GL_RGBA,GLES30.GL_UNSIGNED_BYTE,b); BufferedImage o=new BufferedImage(N,N,1); for(int y=0;y<N;y++)for(int x=0;x<N;x++){int k=(y*N+x)*4; o.setRGB(x,N-1-y,(b.get(k)&255)<<16|(b.get(k+1)&255)<<8|(b.get(k+2)&255));} MemoryUtil.memFree(b); int e=GLES30.glGetError(); if(e!=0) System.out.println("GL ERROR "+e); return o; }
 /** The outlines that the watch shows on the always-on display and while it loads, moved as on the watch. */
 BufferedImage dial(long t){ if(dial==null) dial=new Dial(q->new FileInputStream(A+q)); long m=t/60000; dial.draw(N,t,(int)Math.rint(3*Math.sin(m*2.4)),(int)Math.rint(3*Math.cos(m*2.4))); BufferedImage o=new BufferedImage(N,N,1); o.setRGB(0,0,N,N,dial.picture,0,N); return o; } Dial dial;
 static void save(BufferedImage i,String f)throws Exception{ ImageIO.write(i,"png",new File(f)); }
 static void sheet(List<BufferedImage> l,int cols,String f)throws Exception{ int n=l.get(0).getWidth(); BufferedImage o=new BufferedImage(n*cols,n*((l.size()+cols-1)/cols),1); java.awt.Graphics g=o.getGraphics(); for(int i=0;i<l.size();i++) g.drawImage(l.get(i),n*(i%cols),n*(i/cols),null); save(o,f); }
}
