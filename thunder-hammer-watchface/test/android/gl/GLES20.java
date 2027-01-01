package android.opengl; public class GLES20{
public static void glUseProgram(int a){ EGL14.plain=a!=0&&org.lwjgl.opengles.GLES30.glGetAttribLocation(a,"aAt")>=0; org.lwjgl.opengles.GLES30.glUseProgram(a);}
public static void glUniform4f(int a,float b,float c,float d,float e){org.lwjgl.opengles.GLES30.glUniform4f(a,b,c,d,e);} public static void glUniform1fv(int l,int n,float[] v,int o){org.lwjgl.opengles.GLES30.glUniform1fv(l,v);} public static void glClearColor(float a,float b,float c,float d){org.lwjgl.opengles.GLES30.glClearColor(a,b,c,d);} public static void glClear(int a){org.lwjgl.opengles.GLES30.glClear(a);} public static void glFinish(){org.lwjgl.opengles.GLES30.glFinish();} public static final int GL_COLOR_BUFFER_BIT=0x4000;
public static void glUniform1f(int a,float b){org.lwjgl.opengles.GLES30.glUniform1f(a,b);}
public static void glUniform1i(int a,int b){org.lwjgl.opengles.GLES30.glUniform1i(a,b);}
public static void glUniform2f(int a,float b,float c){org.lwjgl.opengles.GLES30.glUniform2f(a,b,c);}
public static void glUniform3f(int a,float b,float c,float d){org.lwjgl.opengles.GLES30.glUniform3f(a,b,c,d);}
public static void glDisable(int a){org.lwjgl.opengles.GLES30.glDisable(a);}
public static void glEnable(int a){org.lwjgl.opengles.GLES30.glEnable(a);}
public static void glBindBuffer(int a,int b){org.lwjgl.opengles.GLES30.glBindBuffer(a,b);}
public static void glEnableVertexAttribArray(int a){org.lwjgl.opengles.GLES30.glEnableVertexAttribArray(a);}
public static void glAttachShader(int a,int b){org.lwjgl.opengles.GLES30.glAttachShader(a,b);}
public static void glLinkProgram(int a){org.lwjgl.opengles.GLES30.glLinkProgram(a);}
public static void glDeleteShader(int a){org.lwjgl.opengles.GLES30.glDeleteShader(a);}
public static void glShaderSource(int a,String b){org.lwjgl.opengles.GLES30.glShaderSource(a,(EGL14.two()||EGL14.BREAK.equals("shader"))&&b.startsWith("#version 300")?"version 3 is not known here":b);}
public static void glCompileShader(int a){org.lwjgl.opengles.GLES30.glCompileShader(a);}
public static void glActiveTexture(int a){org.lwjgl.opengles.GLES30.glActiveTexture(a);}
public static void glBindTexture(int a,int b){org.lwjgl.opengles.GLES30.glBindTexture(a,b);}
public static void glTexParameteri(int a,int b,int c){org.lwjgl.opengles.GLES30.glTexParameteri(a,b,c);}
public static void glGenerateMipmap(int a){org.lwjgl.opengles.GLES30.glGenerateMipmap(a);}
public static void glDrawArraysInstanced(int m,int f,int n,int k){ org.lwjgl.opengles.GLES30.glDrawArraysInstanced(m,f,n,k); } /** "black": a face draws nothing and the chip says nothing; the plain lines, which have a program of version 1, are drawn */
public static void glDrawArrays(int a,int b,int c){ if(EGL14.BREAK.equals("black")&&!EGL14.plain) return; org.lwjgl.opengles.GLES30.glDrawArrays(a,b,c);}
public static void glViewport(int a,int b,int c,int d){org.lwjgl.opengles.GLES30.glViewport(a,b,c,d);}
public static void glBlendFunc(int a,int b){org.lwjgl.opengles.GLES30.glBlendFunc(a,b);}
public static int glCreateProgram(){return org.lwjgl.opengles.GLES30.glCreateProgram();} public static int glCreateShader(int t){return org.lwjgl.opengles.GLES30.glCreateShader(t);} public static int glGetUniformLocation(int p,String n){return org.lwjgl.opengles.GLES30.glGetUniformLocation(p,n);}
public static String glGetProgramInfoLog(int p){return org.lwjgl.opengles.GLES30.glGetProgramInfoLog(p);} public static String glGetShaderInfoLog(int p){return org.lwjgl.opengles.GLES30.glGetShaderInfoLog(p);} public static int glGetError(){return org.lwjgl.opengles.GLES30.glGetError();}
public static void glGetProgramiv(int p,int q,int[] o,int i){o[i]=org.lwjgl.opengles.GLES30.glGetProgrami(p,q);} public static void glGetShaderiv(int p,int q,int[] o,int i){o[i]=org.lwjgl.opengles.GLES30.glGetShaderi(p,q);}
public static void glGenBuffers(int n,int[] o,int i){o[i]=org.lwjgl.opengles.GLES30.glGenBuffers();} public static void glGenTextures(int n,int[] o,int i){o[i]=org.lwjgl.opengles.GLES30.glGenTextures();}
public static void glUniform3fv(int l,int n,float[] v,int o){org.lwjgl.opengles.GLES30.glUniform3fv(l,v);} public static void glUniform4fv(int l,int n,float[] v,int o){org.lwjgl.opengles.GLES30.glUniform4fv(l,v);} public static void glUniformMatrix3fv(int l,int n,boolean t,float[] v,int o){org.lwjgl.opengles.GLES30.glUniformMatrix3fv(l,t,v);}
public static void glBufferData(int t,int n,java.nio.Buffer d,int u){java.nio.ByteBuffer b=((java.nio.ByteBuffer)d).duplicate();b.limit(b.position()+n);org.lwjgl.opengles.GLES30.glBufferData(t,b,u);}
public static void glVertexAttribPointer(int a,int b,int c,boolean d,int e,int f){org.lwjgl.opengles.GLES30.glVertexAttribPointer(a,b,c,d,e,(long)f);}

public static int glGetAttribLocation(int p,String n){return org.lwjgl.opengles.GLES30.glGetAttribLocation(p,n);} public static void glDisableVertexAttribArray(int a){org.lwjgl.opengles.GLES30.glDisableVertexAttribArray(a);} public static void glVertexAttribPointer(int a,int b,int c,boolean d,int e,java.nio.Buffer f){} public static void glFlush(){org.lwjgl.opengles.GLES30.glFlush();} public static void glBindFramebuffer(int a,int b){org.lwjgl.opengles.GLES30.glBindFramebuffer(a,b);} public static int glCheckFramebufferStatus(int a){return EGL14.BREAK.equals("frames")?0x8CDD:org.lwjgl.opengles.GLES30.glCheckFramebufferStatus(a);} public static void glGenFramebuffers(int n,int[] o,int i){o[i]=org.lwjgl.opengles.GLES30.glGenFramebuffers();}
public static void glReadPixels(int x,int y,int w,int h,int f,int t,java.nio.Buffer b){ java.nio.ByteBuffer d=(java.nio.ByteBuffer)b; org.lwjgl.opengles.GLES30.glReadPixels(x,y,w,h,f,t,d); byte[] p=new byte[w*h*4]; d.duplicate().get(p); EGL14.picture=p; }
public static void glDeleteBuffers(int n,int[] a,int i){ for(int k=0;k<n;k++) org.lwjgl.opengles.GLES30.glDeleteBuffers(a[i+k]); } public static String glGetString(int n){ return org.lwjgl.opengles.GLES30.glGetString(n); }
public static void glColorMask(boolean a,boolean b,boolean c,boolean d){org.lwjgl.opengles.GLES30.glColorMask(a,b,c,d);}
public static void glDeleteFramebuffers(int n,int[] a,int i){org.lwjgl.opengles.GLES30.glDeleteFramebuffers(a[i]);} public static void glDeleteTextures(int n,int[] a,int i){org.lwjgl.opengles.GLES30.glDeleteTextures(a[i]);}
public static void glFramebufferTexture2D(int a,int b,int c,int d,int e){org.lwjgl.opengles.GLES30.glFramebufferTexture2D(a,b,c,d,e);}
/** Android on a watch keeps the points of an ARGB_8888 picture as red, green, blue, alpha; the copy of Android for computers keeps blue first. Put right here, so that the test shows the colours of the watch. */
static java.nio.ByteBuffer red(int w,int h,int g,int k,java.nio.ByteBuffer d){ if(g!=0x1908||k!=0x1401) return d; byte[] p=new byte[w*h*4]; d.duplicate().get(p); for(int i=0;i<p.length;i+=4){ byte q=p[i]; p[i]=p[i+2]; p[i+2]=q; } java.nio.ByteBuffer o=java.nio.ByteBuffer.allocateDirect(p.length); o.put(p); o.flip(); return o; }
public static void glTexImage2D(int t,int l,int f,int w,int h,int b,int g,int y,java.nio.Buffer d){ if(d==null) org.lwjgl.opengles.GLES30.glTexImage2D(t,l,f,w,h,b,g,y,0L); else org.lwjgl.opengles.GLES30.glTexImage2D(t,l,f,w,h,b,g,y,red(w,h,g,y,(java.nio.ByteBuffer)d)); }
public static void glCompressedTexImage2D(int t,int l,int f,int w,int h,int b,int n,java.nio.Buffer d){ java.nio.ByteBuffer q=((java.nio.ByteBuffer)d).duplicate(); q.limit(q.position()+n); org.lwjgl.opengles.GLES30.glCompressedTexImage2D(t,l,f,w,h,b,q); }
public static void glTexSubImage2D(int t,int l,int x,int y,int w,int h,int g,int k,java.nio.Buffer d){ org.lwjgl.opengles.GLES30.glTexSubImage2D(t,l,x,y,w,h,g,k,red(w,h,g,k,(java.nio.ByteBuffer)d)); }
public static void glPixelStorei(int a,int b){ org.lwjgl.opengles.GLES30.glPixelStorei(a,b); }
}
