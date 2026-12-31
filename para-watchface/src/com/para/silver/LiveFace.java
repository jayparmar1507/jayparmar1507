package com.para.silver;

import android.content.Context;
import android.content.res.AssetManager;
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
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.time.ZonedDateTime;
import java.util.ArrayDeque;
import kotlin.Unit;
import kotlin.coroutines.Continuation;

/** The watch face: liquid silver that gathers into the time when the wrist comes up, and flows when it tilts. */
public final class LiveFace extends WatchFaceService {
    @Override protected Object createWatchFace(SurfaceHolder holder, WatchState state, ComplicationSlotsManager slots, CurrentUserStyleRepository style, Continuation<? super WatchFace> next) {
        String why; Spare.Diary diary = null;
        try {
            if (!state.isHeadless()) diary = new Spare.Diary(this); why = diary == null ? null : diary.begin(); if (why == null) why = Spare.trouble();
            if (why == null) { Painter p = new Painter(this, holder, style, state, diary); return new WatchFace(WatchFaceType.ANALOG, p).setTapListener(p); }
        } catch (Exception e) { why = Spare.reason(e); }      // the library would say nothing and leave the glass black
        if (diary != null) diary.good(); return new WatchFace(WatchFaceType.ANALOG, new Spare.Plain(this, holder, style, state, why));
    }

    /** Programs and pictures, made once and used by the face on the wrist and by its picture in the list of faces. They are made on a thread of their own: the graphics chip of a watch may need many seconds for that, and in the meantime the glass shows the dial in outlines. */
    static final class Works implements Renderer.SharedAssets {
        final Kit.Files files; private volatile Kit kit; private final ArrayDeque<Scene> free = new ArrayDeque<Scene>(); /** What went wrong, if anything did. */ volatile String why; private volatile boolean ready, here; private final long begun = SystemClock.elapsedRealtime();

        Works(Kit.Files files, final EGLDisplay display, final EGLConfig config, final EGLContext share) {
            this.files = files; new Thread("getting ready") { @Override public void run() {
                EGLContext own = EGL14.eglCreateContext(display, config, share, Spare.THREE, 0); EGLSurface dot = EGL14.eglCreatePbufferSurface(display, config, Spare.DOT, 0);
                if (Spare.none(own) || dot == null || !EGL14.eglMakeCurrent(display, dot, dot, own)) { here = true; synchronized (Works.this) { Works.this.notifyAll(); } return; }
                make(); EGL14.eglMakeCurrent(display, EGL14.EGL_NO_SURFACE, EGL14.EGL_NO_SURFACE, EGL14.EGL_NO_CONTEXT); EGL14.eglDestroySurface(display, dot); EGL14.eglDestroyContext(display, own); EGL14.eglReleaseThread();
            } }.start();
        }

        /** Loads everything and draws one small picture, because the chip finishes a program only when it is first used. Whatever goes wrong here has to be shown and not to end the app. */
        void make() {
            try { Kit k = new Kit(files); kit = k; k.load(); k.step = "trying"; Scene s = new Scene(k); s.attach(); s.size(90, 90); s.still(1798711716000L); GLES30.glFinish(); s.free(); GLES30.glFinish(); k.step = "done"; } catch (Throwable e) { why = Spare.reason(e); }
            synchronized (this) { ready = true; notifyAll(); }
        }

        /** True when the silver can be drawn. If the other thread could not be used, the work is done here. */
        boolean ready() { if (here) { here = false; make(); } return ready && why == null; }

        /** For a picture that is drawn only once: waits for the silver, but not for ever. */
        synchronized void await(long most) { long end = SystemClock.uptimeMillis() + most; try { while (!ready && !here && SystemClock.uptimeMillis() < end) wait(50); } catch (InterruptedException e) { Thread.currentThread().interrupt(); } }

        /** A word about the loading, if it takes far too long. */
        String late() { long s = (SystemClock.elapsedRealtime() - begun) / 1000; Kit k = kit; return s < 45 ? null : "still getting ready after " + s / 15 * 15 + " seconds: " + (k == null ? "files" : k.step); }

        /** All faces of this app draw in one and the same context, so a scene that is no longer needed goes to the next one, and nothing piles up on the graphics chip. Only for the thread that draws. */
        Scene lend(int w, int h) { Scene s = free.poll(); if (s == null) { s = new Scene(kit); s.attach(); } s.size(w, h); return s; }

        void back(Scene s) { if (why == null) free.push(s); }

        @Override public void onDestroy() { }
    }

    /** Sixty pictures a second, if the watch can keep that up; thirty even ones look better than forty uneven ones. */
    static final class Pace {
        static final long SLOW = 33, QUICK = 16; private static final int MANY = 40, OFTEN = 3; private static final double MOST = .022;
        private int count, times; private double sum; private boolean quick, heavy;

        /** A new session: the watch gets another chance, unless it has failed several times already. */
        void wake() { count = 0; sum = 0; quick = false; heavy = times >= OFTEN; }

        /** How long to wait for the next picture, in milliseconds. gap: seconds since the one before, nought if there was none. */
        long next(double gap, boolean busy) {
            if (quick && gap > 0) { sum += Math.min(gap, .05); if (++count == MANY) { if (sum > MOST * MANY) { heavy = true; times++; } count = 0; sum = 0; } }
            quick = busy && !heavy; return quick ? QUICK : SLOW;
        }
    }

    static final class Painter extends Renderer.GlesRenderer2<Works> implements WatchFace.TapListener {
        private static final int[] PLAIN = {EGL14.EGL_NONE}; private static final long WAITING = 100; /** When the face looks at its own picture, in seconds after waking. */ private static final double[] LOOK = {1.7, 4};
        private final Context context; private final WatchState state; private final Handler main = new Handler(Looper.getMainLooper()); private final Spare.Diary diary; final Tilt tilt; final Pace pace = new Pace(); Scene scene; Plate plate;
        private Works used; private int width, height, looks; private long last; private double lived; private boolean awake, seen;
        /** Stops the sensor when the face is no longer being drawn, whatever the reason. */
        private final Runnable idle = new Runnable() { @Override public void run() { if (SystemClock.elapsedRealtimeNanos() - last > 1400000000L) rest(); else main.postDelayed(this, 1500); } };

        Painter(Context context, SurfaceHolder holder, CurrentUserStyleRepository style, WatchState state, Spare.Diary diary) throws GlesException {
            super(holder, style, state, Pace.SLOW, Spare.COLOURS, PLAIN, Spare.THREE); this.diary = diary; this.context = context; this.state = state; tilt = new Tilt((SensorManager) context.getSystemService(Context.SENSOR_SERVICE));
        }

        /** The library would make the drawing context as version 2 of OpenGL ES, beside a loading context of version 3. Mali chips, which many watches have, refuse to share between the two, and the glass stays black. So the drawing context is made here, as version 3, before the library comes to it. */
        @Override protected Object createSharedAssets(Continuation<? super Works> next) {
            step("graphics"); Renderer.Companion.SharedAssetsHolder h = getSharedAssetsHolder$watchface_release();
            if (!h.eglUiThreadContextInitialized()) { EGLContext c = EGL14.eglCreateContext(getEglDisplay(), getEglConfig(), getEglBackgroundThreadContext(), Spare.THREE, 0); if (!Spare.none(c)) h.setEglUiThreadContext(c); }
            step("the silver"); final AssetManager a = context.getAssets(); return new Works(new Kit.Files() { @Override public InputStream open(String name) throws IOException { return a.open(name); } }, getEglDisplay(), getEglConfig(), getEglBackgroundThreadContext());
        }

        private void step(String s) { if (diary != null) diary.at(s); }

        @Override public Object onUiThreadGlSurfaceCreated(int w, int h, Continuation<? super Unit> next) { width = w; height = h; return Unit.INSTANCE; }

        @Override public void render(ZonedDateTime when, Works works) {
            boolean dim = getRenderParameters().getDrawMode() == DrawMode.AMBIENT;
            if (works.why == null) try { picture(when, works, dim); } catch (RuntimeException | Error e) { works.why = Spare.reason(e); }
            if (works.why != null) { rest(); outlines(works, when, dim, works.why); setInteractiveDrawModeUpdateDelayMillis(1000); if (diary != null) diary.good(); }
            GLES30.glColorMask(false, false, false, true); GLES30.glClearColor(0, 0, 0, 1); GLES30.glClear(GLES30.GL_COLOR_BUFFER_BIT); GLES30.glColorMask(true, true, true, true);
        }

        private int width() { return width > 0 ? width : getScreenBounds().width(); }

        private int height() { return height > 0 ? height : getScreenBounds().height(); }

        private void picture(ZonedDateTime when, Works works, boolean dim) {
            used = works; long utc = when.toInstant().toEpochMilli(), local = utc + when.getOffset().getTotalSeconds() * 1000L;
            boolean list = state.isHeadless() || Math.abs(utc - System.currentTimeMillis()) > 5000; if (list && !dim) works.await(4000);
            if (dim || !works.ready()) { if (works.why != null) return; if (!list) { if (dim) { rest(); if (diary != null && diary.age() > 20) diary.good(); } else setInteractiveDrawModeUpdateDelayMillis(WAITING); } outlines(works, when, dim, works.late()); return; }      // the outlines need nothing that has to be loaded
            if (list) { Scene s = works.lend(width(), height()); s.still(local); works.back(s); return; }      // a picture for the list of faces, which leaves the silver on the wrist alone
            if (scene == null) scene = works.lend(width(), height()); else scene.size(width(), height());
            if (!seen) { seen = true; step("the moving silver"); } live(local);
        }

        @Override public void renderHighlightLayer(ZonedDateTime when, Works works) { GLES30.glClearColor(0, 0, 0, 0); GLES30.glClear(GLES30.GL_COLOR_BUFFER_BIT); }

        private void live(long local) {
            long now = SystemClock.elapsedRealtimeNanos(); double gap = (now - last) / 1e9; last = now; if (!awake || gap > .7) { wake(); gap = 0; }      // the wrist has come up, or the watch is back from another screen
            double dt = gap == 0 ? .016 : Math.min(gap, .1); scene.draw(dt, local, tilt.right(), tilt.top()); setInteractiveDrawModeUpdateDelayMillis(pace.next(gap, scene.busy())); lived += dt; if (looks < LOOK.length && scene.silver.age > LOOK[looks]) { looks++; String dark = scene.examine(); if (dark != null) throw new IllegalStateException(dark); } if (lived > 4 && diary != null) diary.good();
        }

        private void wake() {
            awake = true; scene.wake(); pace.wake(); DisplayManager d = (DisplayManager) context.getSystemService(Context.DISPLAY_SERVICE); Display s = d == null ? null : d.getDisplay(Display.DEFAULT_DISPLAY); tilt.screen(s == null ? Surface.ROTATION_0 : s.getRotation());
            tilt.start(main); main.removeCallbacks(idle); main.postDelayed(idle, 1500);
        }

        private void rest() { if (!awake) return; awake = false; tilt.stop(); main.removeCallbacks(idle); }

        @Override public void onTapEvent(int type, TapEvent tap, ComplicationSlot slot) { if (type != TapType.UP || !awake || scene == null) return; try { scene.touch(tap.getXPos(), tap.getYPos()); } catch (RuntimeException e) { used.why = Spare.reason(e); } invalidate(); }

        private void outlines(Works works, ZonedDateTime when, boolean dim, String say) { if (plate == null) plate = new Plate(works.files); plate.draw(width(), height(), when, dim, say); }

        @Override public void onDestroy() { rest(); if (scene != null) { used.back(scene); scene = null; } if (diary != null) diary.closed(seen); super.onDestroy(); }
    }

    /** The dial in outlines, put on the glass as one picture. It uses nothing of what the silver needs, so it is there when that is not ready or has failed. */
    static final class Plate {
        private static final String POINT = "attribute vec2 aAt; varying vec2 vAt; void main(){ vAt=vec2(aAt.x*.5+.5,.5-aAt.y*.5); gl_Position=vec4(aAt,0.,1.); }", COLOUR = "precision mediump float; varying vec2 vAt; uniform sampler2D uMap; void main(){ gl_FragColor=texture2D(uMap,vAt); }";
        private final int[] map = new int[1], points = new int[1]; private final int program; private final Dial dial; private Bitmap b; private String shown;

        Plate(Kit.Files f) { dial = new Dial(f); program = GLES30.glCreateProgram(); part(GLES30.GL_VERTEX_SHADER, POINT); part(GLES30.GL_FRAGMENT_SHADER, COLOUR); GLES30.glLinkProgram(program); }

        private void part(int type, String source) { int s = GLES30.glCreateShader(type); GLES30.glShaderSource(s, source); GLES30.glCompileShader(s); GLES30.glAttachShader(program, s); GLES30.glDeleteShader(s); }

        void draw(int w, int h, ZonedDateTime t, boolean dim, String say) {
            GLES30.glBindFramebuffer(GLES30.GL_FRAMEBUFFER, 0); GLES30.glViewport(0, 0, w, h); GLES30.glDisable(GLES30.GL_BLEND); GLES30.glDisable(GLES30.GL_SCISSOR_TEST); GLES30.glDisable(GLES30.GL_DEPTH_TEST); GLES30.glBindVertexArray(0); GLES30.glActiveTexture(GLES30.GL_TEXTURE0);
            if (b == null || b.getWidth() != w || b.getHeight() != h) { b = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888); shown = null; }
            if (map[0] == 0) { GLES30.glGenTextures(1, map, 0); ByteBuffer d = ByteBuffer.allocateDirect(32).order(ByteOrder.nativeOrder()); for (float v : new float[]{-1, -1, 1, -1, -1, 1, 1, 1}) d.putFloat(v); d.flip(); GLES30.glGenBuffers(1, points, 0); GLES30.glBindBuffer(GLES30.GL_ARRAY_BUFFER, points[0]); GLES30.glBufferData(GLES30.GL_ARRAY_BUFFER, 32, d, GLES30.GL_STATIC_DRAW); }
            String k = t.toEpochSecond() / 60 + (dim ? "d" : "l") + t.getOffset() + (dim ? null : say); GLES30.glBindTexture(GLES30.GL_TEXTURE_2D, map[0]);
            if (!k.equals(shown)) { shown = k; Spare.paint(new Canvas(b), dial, w, h, t, dim, say); GLES30.glTexParameteri(GLES30.GL_TEXTURE_2D, GLES30.GL_TEXTURE_MIN_FILTER, GLES30.GL_LINEAR); GLES30.glTexParameteri(GLES30.GL_TEXTURE_2D, GLES30.GL_TEXTURE_WRAP_S, GLES30.GL_CLAMP_TO_EDGE); GLES30.glTexParameteri(GLES30.GL_TEXTURE_2D, GLES30.GL_TEXTURE_WRAP_T, GLES30.GL_CLAMP_TO_EDGE); GLUtils.texImage2D(GLES30.GL_TEXTURE_2D, 0, b, 0); }
            int at = GLES30.glGetAttribLocation(program, "aAt"); GLES30.glUseProgram(program); GLES30.glUniform1i(GLES30.glGetUniformLocation(program, "uMap"), 0); GLES30.glBindBuffer(GLES30.GL_ARRAY_BUFFER, points[0]); GLES30.glEnableVertexAttribArray(at); GLES30.glVertexAttribPointer(at, 2, GLES30.GL_FLOAT, false, 8, 0); GLES30.glDrawArrays(GLES30.GL_TRIANGLE_STRIP, 0, 4); GLES30.glDisableVertexAttribArray(at);
        }
    }
}
