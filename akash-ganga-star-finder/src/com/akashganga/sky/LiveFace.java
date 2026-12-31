package com.akashganga.sky;

import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.hardware.SensorManager;
import android.hardware.display.DisplayManager;
import android.opengl.EGL14;
import android.opengl.EGLConfig;
import android.opengl.EGLContext;
import android.opengl.EGLDisplay;
import android.opengl.EGLSurface;
import android.opengl.GLES30;
import android.opengl.GLUtils;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.text.format.DateFormat;
import android.view.Display;
import android.view.Surface;
import android.view.SurfaceHolder;
import androidx.wear.watchface.ComplicationSlot;
import androidx.wear.watchface.ComplicationSlotsManager;
import androidx.wear.watchface.DrawMode;
import androidx.wear.watchface.Renderer;
import androidx.wear.watchface.TapEvent;
import androidx.wear.watchface.TapType;
import androidx.wear.watchface.WatchFace;
import androidx.wear.watchface.WatchFaceService;
import androidx.wear.watchface.WatchFaceType;
import androidx.wear.watchface.WatchState;
import androidx.wear.watchface.style.CurrentUserStyleRepository;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.time.ZonedDateTime;
import kotlin.Unit;
import kotlin.coroutines.Continuation;

/** The watch face: the Akash Ganga watch, which fades away when a star is found above it and comes back after a while. */
public final class LiveFace extends WatchFaceService {
    @Override protected Object createWatchFace(SurfaceHolder holder, WatchState state, ComplicationSlotsManager slots, CurrentUserStyleRepository style, Continuation<? super WatchFace> next) {
        String why; Spare.Diary diary = null;
        try {
            if (!state.isHeadless()) diary = new Spare.Diary(this); why = diary == null ? null : diary.begin(); if (why == null) why = Spare.trouble();
            if (why == null) { Painter p = new Painter(this, holder, style, state, diary); return new WatchFace(WatchFaceType.ANALOG, p).setTapListener(p); }
        } catch (Exception e) { why = Spare.reason(e); }      // the library would say nothing and leave the glass black
        if (diary != null) diary.good(); return new WatchFace(WatchFaceType.DIGITAL, new Spare.Plain(this, holder, style, state, why));
    }

    /** Programs, pictures and stars, made once and used by the face on the wrist and by its picture in the list of faces. What the first picture needs comes at once; the rest is made beside the drawing. */
    static final class Works implements Renderer.SharedAssets {
        final Scene scene; /** What went wrong, if anything did. */ volatile String why; private volatile boolean ready, here;

        Works(Context c, final EGLDisplay display, final EGLConfig config, final EGLContext share) {
            Scene s = null; try { Album a = new Album(c.getAssets()); a.unpack(); Catalog sky = new Catalog(a); s = new Scene(sky, new Finder(sky, null), new Gfx(a, a), a); s.first(); } catch (IOException | RuntimeException | OutOfMemoryError e) { why = Spare.reason(e); } scene = s;
            if (why == null) new Thread("galaxy") { @Override public void run() {
                EGLContext own = EGL14.eglCreateContext(display, config, share, Spare.THREE, 0); EGLSurface dot = EGL14.eglCreatePbufferSurface(display, config, Spare.DOT, 0);
                if (Spare.none(own) || dot == null || !EGL14.eglMakeCurrent(display, dot, dot, own)) { here = true; return; }
                make(); EGL14.eglMakeCurrent(display, EGL14.EGL_NO_SURFACE, EGL14.EGL_NO_SURFACE, EGL14.EGL_NO_CONTEXT); EGL14.eglDestroySurface(display, dot); EGL14.eglDestroyContext(display, own); EGL14.eglReleaseThread();
            } }.start();
        }

        private void make() { try { scene.rest(); } catch (RuntimeException | OutOfMemoryError e) { why = Spare.reason(e); } synchronized (this) { ready = true; notifyAll(); } }

        /** True when everything is there. If the second thread could not be used, the work is done here. */
        boolean ready() { if (here) { here = false; make(); } return ready; }

        /** For a picture that is drawn only once and must be complete. */
        synchronized void await(long most) { long end = SystemClock.uptimeMillis() + most; try { while (!ready() && why == null && SystemClock.uptimeMillis() < end) wait(50); } catch (InterruptedException e) { Thread.currentThread().interrupt(); } }

        @Override public void onDestroy() { }
    }

    static final class Painter extends Renderer.GlesRenderer2<Works> implements WatchFace.TapListener, Place.Moved, Cover.Face {
        private static final int[] PLAIN = {EGL14.EGL_NONE};
        private static final long SLOW = 33, QUICK = 16, WAITING = 100, SELDOM = 600000;
        private final Context context; private final WatchState state; private final Handler main = new Handler(Looper.getMainLooper()); private final Spare.Diary diary; final Pointing pointing; final Place place; Scene scene; Note note;
        private int width, height; private long last, asked = -SELDOM; private boolean awake, told, whole; private int drawn, was; private long finished;
        /** True while nothing of the watch, such as its messages or quick settings, can have been drawn over the face. */
        private boolean front; private volatile double latitude = 20, longitude = 78;
        /** Stops the compass when the face is no longer being drawn, whatever the reason. */
        private final Runnable idle = new Runnable() { @Override public void run() { if (SystemClock.elapsedRealtimeNanos() - last > 1400000000L) rest(); else main.postDelayed(this, 1500); } }, enough = new Runnable() { @Override public void run() { place.stop(); } };

        Painter(Context context, SurfaceHolder holder, CurrentUserStyleRepository style, WatchState state, Spare.Diary diary) throws GlesException {
            super(holder, style, state, SLOW, Spare.COLOURS, PLAIN, Spare.THREE); this.diary = diary; this.context = context; this.state = state;
            pointing = new Pointing((SensorManager) context.getSystemService(Context.SENSOR_SERVICE)); place = new Place(context, this);
        }

        /** The library would make the drawing context as version 2 of OpenGL ES, beside a loading context of version 3. Mali chips, which this watch has, refuse to share between the two, and the glass stays black. So the drawing context is made here, as version 3, before the library comes to it. */
        @Override protected Object createSharedAssets(Continuation<? super Works> next) {
            step("graphics"); Renderer.Companion.SharedAssetsHolder h = getSharedAssetsHolder$watchface_release();
            if (!h.eglUiThreadContextInitialized()) { EGLContext c = EGL14.eglCreateContext(getEglDisplay(), getEglConfig(), getEglBackgroundThreadContext(), Spare.THREE, 0); if (!Spare.none(c)) h.setEglUiThreadContext(c); }
            step("the first picture"); return new Works(context, getEglDisplay(), getEglConfig(), getEglBackgroundThreadContext());
        }

        private void step(String s) { if (diary != null) diary.at(s); }

        @Override public Object onUiThreadGlSurfaceCreated(int w, int h, Continuation<? super Unit> next) { width = w; height = h; if (scene != null) scene.size(w, h); return Unit.INSTANCE; }

        @Override public void render(ZonedDateTime when, Works works) {
            boolean dim = getRenderParameters().getDrawMode() == DrawMode.AMBIENT;
            if (works.why == null) try { picture(when, works, dim); } catch (RuntimeException | OutOfMemoryError e) { works.why = Spare.reason(e); }
            if (works.why != null) { rest(); if (note == null) note = new Note(); note.draw(width(), height(), when, dim, DateFormat.is24HourFormat(context), works.why); setInteractiveDrawModeUpdateDelayMillis(1000); if (diary != null) diary.good(); }
            GLES30.glColorMask(false, false, false, true); GLES30.glClearColor(0, 0, 0, 1); GLES30.glClear(GLES30.GL_COLOR_BUFFER_BIT); GLES30.glColorMask(true, true, true, true); finished = SystemClock.uptimeMillis();
        }

        private int width() { return width > 0 ? width : getScreenBounds().width(); }

        private int height() { return height > 0 ? height : getScreenBounds().height(); }

        private void picture(ZonedDateTime when, Works works, boolean dim) {
            if (scene == null) { scene = new Scene(works.scene, new Finder(works.scene.sky, new Buzz(context))); scene.attach(); scene.size(width(), height()); place.guess(works.scene.sky.places); step("loading the galaxy"); }
            if (!whole) { if (state.isHeadless()) works.await(8000); if (works.ready() && works.why == null) { whole = true; scene.open(works.scene); step("the moving picture"); } if (works.why != null) return; }
            long utc = when.toInstant().toEpochMilli(), local = utc + when.getOffset().getTotalSeconds() * 1000L;
            if (!whole) { scene.ambient(utc, local, latitude, longitude); setInteractiveDrawModeUpdateDelayMillis(WAITING); }      // the still dial tells the time until the galaxy is ready
            else if (state.isHeadless() || Math.abs(utc - System.currentTimeMillis()) > 5000) scene.still(utc, local, latitude, longitude, dim);
            else if (dim) { rest(); Cover.close(this); scene.ambient(utc, local, latitude, longitude); }
            else { live(utc, local); if (++drawn == 40 && diary != null) diary.good(); }
        }

        @Override public void renderHighlightLayer(ZonedDateTime when, Works works) { GLES30.glClearColor(0, 0, 0, 0); GLES30.glClear(GLES30.GL_COLOR_BUFFER_BIT); }

        private void live(long utc, long local) {
            long now = SystemClock.elapsedRealtimeNanos(); if (!awake || (scene.stage.state != Stage.WATCH && last != 0 && now - last > 700000000L && !Cover.there())) wake();      // back from another screen: the clock
            double dt = last == 0 ? .016 : Math.min(.1, (now - last) / 1e9); last = now;
            double[] view = pointing.view(dt); scene.lean = pointing.lean(dt); scene.stage.live = pointing.heard(); scene.draw(dt, utc, local, view, pointing.hand(), latitude, longitude);
            int s = scene.stage.state; if (s == Stage.LEAVING && was == Stage.WATCH && front && !barred()) Cover.open(context, this); was = s;
            if (!told && scene.stage.state == Stage.SKY && scene.finder.focus == null && !place.allowed() && !place.offered()) { told = true; scene.say("Touch me once", "I will find your place", 5); }
            setInteractiveDrawModeUpdateDelayMillis(scene.busy() ? QUICK : SLOW);
        }

        /** The wrist has come up: the watch is there at once, the compass starts, and the place is looked at again. */
        private void wake() {
            awake = true; last = 0; front = true; was = Stage.WATCH; scene.wake(); scene.h24 = DateFormat.is24HourFormat(context); DisplayManager d = (DisplayManager) context.getSystemService(Context.DISPLAY_SERVICE); Display s = d == null ? null : d.getDisplay(Display.DEFAULT_DISPLAY); pointing.screen(s == null ? Surface.ROTATION_0 : s.getRotation());
            pointing.start(main); place.guess(scene.sky.places); if (place.old() && SystemClock.elapsedRealtime() - asked >= SELDOM) { asked = SystemClock.elapsedRealtime(); place.start(); main.postDelayed(enough, 20000); } main.removeCallbacks(idle); main.postDelayed(idle, 1500);
        }

        private void rest() { if (!awake) return; awake = false; pointing.stop(); place.stop(); main.removeCallbacks(idle); main.removeCallbacks(enough); }

        @Override public void onTapEvent(int type, TapEvent tap, ComplicationSlot slot) {
            if (type == TapType.CANCEL) front = false; if (type != TapType.UP || !whole) return; front = true; touched();
        }

        @Override public void touched() {
            if (!place.allowed() && !place.offered()) { place.offer(); try { context.startActivity(new Intent(context, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); Cover.close(this); return; } catch (RuntimeException e) { /* the sky opens here instead */ } }
            if (!scene.stage.tap()) scene.finder.next(1); invalidate();
        }

        // ---- the clear sheet over the face, for the top button ----

        @Override public boolean showing() { return awake && whole && scene.stage.state != Stage.WATCH; }

        @Override public long drawn() { return finished; }

        @Override public void turned(int way) { if (!scene.stage.tap()) scene.finder.next(way); invalidate(); }

        @Override public void clock() { if (scene != null && awake) { scene.clock(pointing.view(0)); invalidate(); } }

        @Override public void sheet(boolean works) { int n = notes().getInt("hidden", 0); if (!works) last = 0; if (!works || n > 0) notes().edit().putInt("hidden", works ? 0 : n + 1).apply(); }

        /** This watch has shown twice in a row that it does not draw the face under a sheet. */
        private boolean barred() { return notes().getInt("hidden", 0) >= 2; }

        private SharedPreferences notes() { return context.createDeviceProtectedStorageContext().getSharedPreferences("face", Context.MODE_PRIVATE); }

        @Override public void moved(double lat, double lon, double altitude, boolean measured) { latitude = lat; longitude = lon; pointing.place(lat, lon, altitude, System.currentTimeMillis()); }

        @Override public void onDestroy() { rest(); Cover.close(this); if (diary != null) diary.closed(); super.onDestroy(); }
    }

    /** The spare clock, put on the glass as one picture, for when the galaxy fails after the drawing has begun. */
    static final class Note {
        private final Gfx.Program p = Gfx.program("attribute vec2 aAt; varying vec2 vAt; void main(){ vAt=vec2(aAt.x*.5+.5,.5-aAt.y*.5); gl_Position=vec4(aAt,0.,1.); }", "precision mediump float; varying vec2 vAt; uniform sampler2D uMap; void main(){ gl_FragColor=texture2D(uMap,vAt); }");
        private final int[] map = new int[1], points = new int[1]; private Bitmap b; private long shown = -1;

        void draw(int w, int h, ZonedDateTime t, boolean dim, boolean h24, String why) {
            if (b == null) { b = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888); GLES30.glGenTextures(1, map, 0); ByteBuffer d = ByteBuffer.allocateDirect(32).order(ByteOrder.nativeOrder()); for (float v : new float[]{-1, -1, 1, -1, -1, 1, 1, 1}) d.putFloat(v); points[0] = Gfx.buffer(d); }
            long k = (t.toEpochSecond() / 60) * 2 + (dim ? 1 : 0); GLES30.glActiveTexture(GLES30.GL_TEXTURE0); GLES30.glBindTexture(GLES30.GL_TEXTURE_2D, map[0]);
            if (k != shown) { shown = k; Spare.paint(new Canvas(b), w, h, t, dim, h24, why); GLES30.glTexParameteri(GLES30.GL_TEXTURE_2D, GLES30.GL_TEXTURE_MIN_FILTER, GLES30.GL_LINEAR); GLES30.glTexParameteri(GLES30.GL_TEXTURE_2D, GLES30.GL_TEXTURE_WRAP_S, GLES30.GL_CLAMP_TO_EDGE); GLES30.glTexParameteri(GLES30.GL_TEXTURE_2D, GLES30.GL_TEXTURE_WRAP_T, GLES30.GL_CLAMP_TO_EDGE); GLUtils.texImage2D(GLES30.GL_TEXTURE_2D, 0, b, 0); }
            GLES30.glViewport(0, 0, w, h); GLES30.glDisable(GLES30.GL_BLEND); GLES30.glBindVertexArray(0); int at = GLES30.glGetAttribLocation(p.id, "aAt"); p.use().map("uMap", 0); GLES30.glBindBuffer(GLES30.GL_ARRAY_BUFFER, points[0]); GLES30.glEnableVertexAttribArray(at); GLES30.glVertexAttribPointer(at, 2, GLES30.GL_FLOAT, false, 8, 0); GLES30.glDrawArrays(GLES30.GL_TRIANGLE_STRIP, 0, 4); GLES30.glDisableVertexAttribArray(at);
        }
    }
}
