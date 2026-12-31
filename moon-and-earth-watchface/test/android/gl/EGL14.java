package android.opengl;
import java.nio.*;import java.util.*;import org.lwjgl.PointerBuffer;import org.lwjgl.egl.*;import org.lwjgl.opengles.*;import org.lwjgl.system.MemoryStack;
/** Android's EGL on this computer's software graphics chip. RULE says how a context asked for as version 2 behaves:
 *  "free" gives the newest version, as some drivers do; "strict" gives version 2 and nothing more; "refuse" will not share between 2 and 3.
 *  BREAK makes something go wrong: "chip" knows no version 3, "shader" understands no program, "frames" cannot draw into pictures, "black" draws nothing and says nothing. */
public class EGL14{
 public static String RULE="free"; public static volatile String BREAK=""; static volatile boolean plain; public static final List<String> log=Collections.synchronizedList(new ArrayList<String>()); public static volatile int swaps; public static volatile byte[] picture; public static volatile boolean keep;
 public static final EGLDisplay EGL_NO_DISPLAY=new EGLDisplay(0); public static final EGLContext EGL_NO_CONTEXT=new EGLContext(0,0); public static final EGLSurface EGL_NO_SURFACE=new EGLSurface(0);
 public static final int EGL_NONE=0x3038,EGL_RENDERABLE_TYPE=0x3040,EGL_RED_SIZE=0x3024,EGL_GREEN_SIZE=0x3023,EGL_BLUE_SIZE=0x3022,EGL_ALPHA_SIZE=0x3021,EGL_CONTEXT_CLIENT_VERSION=0x3098,EGL_WIDTH=0x3057,EGL_HEIGHT=0x3056,EGL_DRAW=0x3059,EGL_SURFACE_TYPE=0x3033,EGL_WINDOW_BIT=4,EGL_PBUFFER_BIT=1,EGL_SUCCESS=0x3000,EGL_DEFAULT_DISPLAY=0;
 static int error=0x3000; static final ThreadLocal<EGLContext> now=new ThreadLocal<>(); static final ThreadLocal<EGLSurface> on=new ThreadLocal<>(); static final Map<Long,EGLContext> made=new HashMap<>(); static long display;
 static boolean two(){ EGLContext c=now.get(); return c!=null&&c.version==2&&!RULE.equals("free"); }
 public static EGLDisplay eglGetDisplay(int d){ if(display==0) display=EGL10.eglGetDisplay(0L); return new EGLDisplay(display); }
 public static boolean eglInitialize(EGLDisplay d,int[] a,int x,int[] b,int y){ int[] p=new int[1],q=new int[1]; boolean ok=EGL10.eglInitialize(d.h,p,q); a[x]=p[0]; b[y]=q[0]; try{ EGL.getCapabilities(); EGL.createDisplayCapabilities(d.h,p[0],q[0]); }catch(RuntimeException e){} EGL12.eglBindAPI(EGL12.EGL_OPENGL_ES_API); return ok; }
 public static boolean eglTerminate(EGLDisplay d){ log.add("terminate"); return true; }
 public static int eglGetError(){ int e=error; error=0x3000; return e; }
 /** windows are plain surfaces here */
 static int[] noWindow(int[] a){ a=a.clone(); for(int i=0;i+1<a.length;i+=2) if(a[i]==EGL_SURFACE_TYPE) a[i+1]=EGL_PBUFFER_BIT; return a; }
 static IntBuffer list(MemoryStack s,int[] a,int... more){ IntBuffer b=s.mallocInt(a.length+more.length); b.put(more); b.put(a); b.flip(); return b; }
 public static boolean eglChooseConfig(EGLDisplay d,int[] a,int o,EGLConfig[] c,int co,int n,int[] k,int ko){ try(MemoryStack s=MemoryStack.stackPush()){ PointerBuffer p=s.mallocPointer(n); IntBuffer i=s.mallocInt(1); boolean ok=EGL10.eglChooseConfig(d.h,list(s,noWindow(a),EGL_SURFACE_TYPE,EGL_PBUFFER_BIT),p,i); k[ko]=i.get(0); for(int j=0;j<k[ko]&&j<n;j++) c[co+j]=new EGLConfig(p.get(j)); return ok; } }
 public static EGLContext eglCreateContext(EGLDisplay d,EGLConfig c,EGLContext share,int[] a,int o){ int v=1; for(int i=0;i+1<a.length;i+=2) if(a[i]==EGL_CONTEXT_CLIENT_VERSION) v=a[i+1]; log.add("context "+v+(share.h==0?"":" shared with "+share.version)+" on "+Thread.currentThread().getName());
  if(share.h!=0&&share.version!=v&&RULE.equals("refuse")||v==3&&BREAK.equals("chip")){ error=0x3009; return EGL_NO_CONTEXT; }
  try(MemoryStack s=MemoryStack.stackPush()){ long x=EGL10.eglCreateContext(d.h,c.h,share.h,s.ints(EGL_CONTEXT_CLIENT_VERSION,3,EGL_NONE)); if(x==0) error=EGL10.eglGetError(); return new EGLContext(x,v); } }
 static EGLSurface pad(EGLDisplay d,EGLConfig c,int w,int h){ try(MemoryStack s=MemoryStack.stackPush()){ return new EGLSurface(EGL10.eglCreatePbufferSurface(d.h,c.h,s.ints(EGL_WIDTH,w,EGL_HEIGHT,h,EGL_NONE))); } }
 public static EGLSurface eglCreateWindowSurface(EGLDisplay d,EGLConfig c,Object w,int[] a,int o){ log.add("window"); return pad(d,c,450,450); }
 public static EGLSurface eglCreatePbufferSurface(EGLDisplay d,EGLConfig c,int[] a,int o){ int w=1,h=1; for(int i=0;i+1<a.length;i+=2){ if(a[i]==EGL_WIDTH) w=a[i+1]; if(a[i]==EGL_HEIGHT) h=a[i+1]; } return pad(d,c,w,h); }
 public static boolean eglMakeCurrent(EGLDisplay d,EGLSurface a,EGLSurface b,EGLContext c){ if(a.h!=0&&c.h==0){ error=0x3009; return false; } boolean ok=EGL10.eglMakeCurrent(d.h,a.h,b.h,c.h); if(!ok){ error=EGL10.eglGetError(); return false; } now.set(c); on.set(a); if(c.h!=0) GLES.createCapabilities(); else GLES.setCapabilities(null); return true; }
 public static EGLContext eglGetCurrentContext(){ EGLContext c=now.get(); return c==null?EGL_NO_CONTEXT:c; } public static EGLSurface eglGetCurrentSurface(int w){ EGLSurface s=on.get(); return s==null?EGL_NO_SURFACE:s; }
 public static boolean eglSwapBuffers(EGLDisplay d,EGLSurface s){ if(keep){ org.lwjgl.opengles.GLES30.glFinish(); ByteBuffer b=ByteBuffer.allocateDirect(450*450*4); org.lwjgl.opengles.GLES30.glReadPixels(0,0,450,450,0x1908,0x1401,b); byte[] p=new byte[b.capacity()]; b.get(p); picture=p; keep=false; } swaps++; return true; }
 public static boolean eglDestroyContext(EGLDisplay d,EGLContext c){ return EGL10.eglDestroyContext(d.h,c.h); } public static boolean eglDestroySurface(EGLDisplay d,EGLSurface s){ return s.h==0||EGL10.eglDestroySurface(d.h,s.h); }
 public static boolean eglReleaseThread(){ return true; }
}