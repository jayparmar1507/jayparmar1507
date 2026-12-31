package android.opengl;
/** Plain handles in place of Android's. */
class EGLObjectHandle{ final long h; EGLObjectHandle(long h){this.h=h;} public long getNativeHandle(){return h;} public boolean equals(Object o){ return o!=null&&o.getClass()==getClass()&&((EGLObjectHandle)o).h==h; } public int hashCode(){ return (int)h; } }
