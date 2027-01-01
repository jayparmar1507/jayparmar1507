package com.thunder.hammer;

import android.content.Context;
import android.content.res.AssetManager;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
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
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.time.ZonedDateTime;
import java.util.ArrayDeque;
import kotlin.Unit;
import kotlin.coroutines.Continuation;

/** The watch face: how it starts, how fast it draws, when it rests, and what happens if something fails. */
public final class LiveFace extends WatchFaceService {
    /** Where the plain hands begin and where the plain date stands: see Spare. */
    private static final double HOLE = 0, DATE = -140;

    @Override protected Object createWatchFace(SurfaceHolder holder, WatchState state, ComplicationSlotsManager slots, CurrentUserStyleRepository style, Continuation<? super WatchFace> next) {
        String why; Spare.Diary diary = null;
        try {
            if (!state.isHeadless()) diary = new Spare.Diary(this, "hammer"); why = diary == null ? null : diary.begin(); if (why == null) why = Spare.trouble();
            if (why == null) { Painter p = new Painter(this, holder, style, state, diary); return new WatchFace(WatchFaceType.ANALOG, p).setTapListener(p); }
        } catch (Exception e) { why = Spare.reason(e); }      // the library would say nothing and leave the glass black
        if (diary != null) diary.good(); return new WatchFace(WatchFaceType.ANALOG, new Spare.Plain(HOLE, DATE, holder, style, state, why));
    }

    /** Programs and pictures, made once and used by the face on the wrist and by its picture in the list of faces. They are made on a thread of their own: the graphics chip of a watch may need many seconds for that, and in the meantime the glass shows hands and marks in plain lines. */
    static final class Works implements Renderer.SharedAssets {
        private final Kit.Files files; private volatile Kit kit; private volatile String step = "files"; private final ArrayDeque<Stage> free = new ArrayDeque<Stage>(); /** What went wrong, if anything did. */ volatile String why; private volatile boolean ready, here; private final long begun = SystemClock.elapsedRealtime();

        Works(Kit.Files files, final EGLDisplay display, final EGLConfig config, final EGLContext share) {
            this.files = files; new Thread("getting ready") { @Override public void run() {
                EGLContext own = EGL14.eglCreateContext(display, config, share, Spare.THREE, 0); EGLSurface dot = EGL14.eglCreatePbufferSurface(display, config, Spare.DOT, 0);
                if (Spare.none(own) || dot == null || !EGL14.eglMakeCurrent(display, dot, dot, own)) { here = true; synchronized (Works.this) { Works.this.notifyAll(); } return; }
                make(); EGL14.eglMakeCurrent(display, EGL14.EGL_NO_SURFACE, EGL14.EGL_NO_SURFACE, EGL14.EGL_NO_CONTEXT); EGL14.eglDestroySurface(display, dot); EGL14.eglDestroyContext(display, own); EGL14.eglReleaseThread();
            } }.start();
        }

        /** Loads everything and draws one small picture, because the chip finishes a program only when it is first used. Whatever goes wrong here has to be shown and not to end the app. */
        void make() {
            try { Kit k = new HammerKit(files); step = "programs"; k.load(); step = "trying"; Stage s = k.stage(); s.attach(); s.size(64, 64); s.still(1798711716000L, 1798731516000L, false); s.rehearse(); GLES30.glFinish(); kit = k; step = "done"; } catch (Throwable e) { why = Spare.reason(e); }
            synchronized (this) { ready = true; notifyAll(); }
        }

        /** True when the face can be drawn. If the other thread could not be used, the work is done here. */
        boolean ready() { if (here) { here = false; make(); } return ready && why == null; }

        /** For a picture that is drawn only once: waits for the real one, but not for ever. */
        synchronized void await(long most) { long end = SystemClock.uptimeMillis() + most; try { while (!ready && !here && SystemClock.uptimeMillis() < end) wait(50); } catch (InterruptedException e) { Thread.currentThread().interrupt(); } }

        /** A word about the loading, if it takes far too long. */
        String late() { long s = (SystemClock.elapsedRealtime() - begun) / 1000; return s < 45 ? null : "still getting ready after " + s / 15 * 15 + " seconds: " + step; }

        /** All pictures of this face are drawn in one and the same context, so a scene that is no longer needed goes to the next one, and nothing piles up on the graphics chip. Only for the thread that draws. */
        Stage lend(int w, int h) { Stage s = free.poll(); if (s == null) { s = kit.stage(); s.attach(); } s.size(w, h); return s; }

        void back(Stage s) { s.close(); if (why == null) free.push(s); }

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

    /** Any picture that Android can read. */
    static Kit.Picture read(InputStream in) throws IOException {
        BitmapFactory.Options o = new BitmapFactory.Options(); o.inPremultiplied = false; o.inScaled = false; o.inPreferredConfig = Bitmap.Config.ARGB_8888; Bitmap b; try { b = BitmapFactory.decodeStream(in, null, o); } finally { in.close(); } if (b == null) throw new IOException("a picture cannot be read");
        ByteBuffer d = ByteBuffer.allocateDirect(b.getWidth() * b.getHeight() * 4).order(ByteOrder.nativeOrder()); b.copyPixelsToBuffer(d); d.flip(); Kit.Picture p = new Kit.Picture(b.getWidth(), b.getHeight(), d); b.recycle(); return p;
    }

    /** The pictures of the film, unpacked one after the other into the same two pieces of memory. */
    static final class Unpacker implements Kit.Decoder {
        private Bitmap again;

        @Override public Kit.Picture read(byte[] b, int n, Kit.Picture into) throws IOException {
            BitmapFactory.Options o = new BitmapFactory.Options(); o.inMutable = true; o.inScaled = false; o.inPreferredConfig = Bitmap.Config.ARGB_8888; o.inBitmap = again; Bitmap m; try { m = BitmapFactory.decodeByteArray(b, 0, n, o); } catch (IllegalArgumentException e) { o.inBitmap = null; m = BitmapFactory.decodeByteArray(b, 0, n, o); } if (m == null) throw new IOException("a picture of the film cannot be read"); again = m;
            int w = m.getWidth(), h = m.getHeight(); if (into == null || into.w != w || into.h != h) into = new Kit.Picture(w, h, ByteBuffer.allocateDirect(w * h * 4).order(ByteOrder.nativeOrder())); into.rgba.clear(); m.copyPixelsToBuffer(into.rgba); into.rgba.flip(); return into;
        }
    }

    static final class Painter extends Renderer.GlesRenderer2<Works> implements WatchFace.TapListener {
        private static final int[] PLAIN = {EGL14.EGL_NONE}; private static final long WAITING = 100; /** When the face looks at its own picture, in seconds after waking. */ private static final double[] LOOK = {2.2, 5};
        private final Context context; private final WatchState state; private final Handler main = new Handler(Looper.getMainLooper()); private final Spare.Diary diary; final Tilt tilt; final Pace pace = new Pace(); Stage scene; private Plate plate;
        private Works used; private int width, height, looks; private long last; private double lived, up; private boolean awake, seen;
        /** Stops the sensor when the face is no longer being drawn, whatever the reason. */
        private final Runnable idle = new Runnable() { @Override public void run() { if (SystemClock.elapsedRealtimeNanos() - last > 1400000000L) rest(); else main.postDelayed(this, 1500); } };

        Painter(LiveFace context, SurfaceHolder holder, CurrentUserStyleRepository style, WatchState state, Spare.Diary diary) throws GlesException {
            super(holder, style, state, Pace.SLOW, Spare.COLOURS, PLAIN, Spare.THREE); this.diary = diary; this.context = context; this.state = state; tilt = new Tilt((SensorManager) context.getSystemService(Context.SENSOR_SERVICE));
        }

        /** The library would make the drawing context as version 2 of OpenGL ES, beside a loading context of version 3. Mali chips, which many watches have, refuse to share between the two, and the glass stays black. So the drawing context is made here, as version 3, before the library comes to it. */
        @Override protected Object createSharedAssets(Continuation<? super Works> next) {
            step("graphics"); Renderer.Companion.SharedAssetsHolder h = getSharedAssetsHolder$watchface_release();
            if (!h.eglUiThreadContextInitialized()) { EGLContext c = EGL14.eglCreateContext(getEglDisplay(), getEglConfig(), getEglBackgroundThreadContext(), Spare.THREE, 0); if (!Spare.none(c)) h.setEglUiThreadContext(c); }
            step("the pictures"); final AssetManager a = context.getAssets(); return new Works(new Kit.Files() { @Override public InputStream open(String name) throws IOException { return a.open(name); } @Override public Kit.Picture picture(String name) throws IOException { return read(a.open(name)); } @Override public Kit.Decoder decoder() { return new Unpacker(); } }, getEglDisplay(), getEglConfig(), getEglBackgroundThreadContext());
        }

        private void step(String s) { if (diary != null) diary.at(s); }

        @Override public Object onUiThreadGlSurfaceCreated(int w, int h, Continuation<? super Unit> next) { width = w; height = h; return Unit.INSTANCE; }

        @Override public void render(ZonedDateTime when, Works works) {
            boolean dim = getRenderParameters().getDrawMode() == DrawMode.AMBIENT;
            if (works.why == null) try { picture(when, works, dim); } catch (RuntimeException | Error e) { works.why = Spare.reason(e); }
            if (works.why != null) { rest(); outlines(works, when, dim, works.why); setInteractiveDrawModeUpdateDelayMillis(1000); if (diary != null) diary.good(); }
            GLES30.glColorMask(false, false, false, true); GLES30.glClearColor(0, 0, 0, 1); GLES30.glClear(GLES30.GL_COLOR_BUFFER_BIT); GLES30.glColorMask(true, true, true, true);
        }

        /** A graphics chip may fail without a word. So the face looks at its own picture in the beginning: the marks for the hours are always bright. Null if they are, or else what can be said. */
        private String examine() {
            int w = width(), h = height(); ByteBuffer b = ByteBuffer.allocateDirect(w * h * 4).order(ByteOrder.nativeOrder()); GLES30.glBindFramebuffer(GLES30.GL_FRAMEBUFFER, 0); GLES30.glReadPixels(0, 0, w, h, GLES30.GL_RGBA, GLES30.GL_UNSIGNED_BYTE, b); int lit = 0; for (int i = 0; i < w * h; i++) if (Math.max(b.get(4 * i) & 255, b.get(4 * i + 2) & 255) > 110) lit++;
            double share = 100. * lit / w / h; if (share > .5) return null; StringBuilder s = new StringBuilder("dark " + Math.rint(share * 100) / 100); for (int i = 0, e; i < 6 && (e = GLES30.glGetError()) != 0; i++) s.append(" e").append(Integer.toHexString(e)); return s.append(" ").append(GLES30.glGetString(GLES30.GL_RENDERER)).append(" ").append(GLES30.glGetString(GLES30.GL_VERSION)).toString();
        }

        private int width() { return width > 0 ? width : getScreenBounds().width(); }

        private int height() { return height > 0 ? height : getScreenBounds().height(); }

        private void picture(ZonedDateTime when, Works works, boolean dim) {
            used = works; long utc = when.toInstant().toEpochMilli(), local = utc + when.getOffset().getTotalSeconds() * 1000L;
            boolean list = state.isHeadless() || Math.abs(utc - System.currentTimeMillis()) > 5000; if (list && !dim) works.await(4000);
            if (dim && !list) { rest(); if (diary != null && diary.age() > 20) diary.good(); }
            if (!works.ready()) { if (works.why != null) return; if (!dim && !list) setInteractiveDrawModeUpdateDelayMillis(WAITING); outlines(works, when, dim, works.late()); return; }      // the plain lines need nothing that has to be loaded
            if (list) { Stage s = works.lend(width(), height()); s.still(utc, local, dim); works.back(s); return; }      // a picture for the list of faces, which leaves the face on the wrist alone
            if (scene == null) scene = works.lend(width(), height()); else scene.size(width(), height());
            if (!seen) { seen = true; step("the moving picture"); } if (dim) scene.ambient(utc, local); else live(utc, local);
        }

        @Override public void renderHighlightLayer(ZonedDateTime when, Works works) { GLES30.glClearColor(0, 0, 0, 0); GLES30.glClear(GLES30.GL_COLOR_BUFFER_BIT); }

        private void live(long utc, long local) {
            long now = SystemClock.elapsedRealtimeNanos(); double gap = (now - last) / 1e9; last = now; if (!awake || gap > .7) { wake(); gap = 0; }      // the wrist has come up, or the watch is back from another screen
            double dt = gap == 0 ? .016 : Math.min(gap, .1); scene.draw(dt, utc, local, tilt.right(), tilt.top()); setInteractiveDrawModeUpdateDelayMillis(pace.next(gap, scene.busy())); lived += dt; up += dt; if (looks < LOOK.length && up > LOOK[looks] && scene.whole()) { looks++; String dark = examine(); if (dark != null) throw new IllegalStateException(dark); } if (lived > 4 && diary != null) diary.good();
        }

        private void wake() {
            awake = true; up = 0; scene.clock(DateFormat.is24HourFormat(context)); scene.wake(); pace.wake(); DisplayManager d = (DisplayManager) context.getSystemService(Context.DISPLAY_SERVICE); Display s = d == null ? null : d.getDisplay(Display.DEFAULT_DISPLAY); tilt.screen(s == null ? Surface.ROTATION_0 : s.getRotation());
            tilt.start(main); main.removeCallbacks(idle); main.postDelayed(idle, 1500);
        }

        private void rest() { if (!awake) return; awake = false; if (scene != null) scene.rest(); tilt.stop(); main.removeCallbacks(idle); }

        @Override public void onTapEvent(int type, TapEvent tap, ComplicationSlot slot) { if (type != TapType.UP || !awake || scene == null) return; try { scene.touch(tap.getXPos(), tap.getYPos()); } catch (RuntimeException e) { used.why = Spare.reason(e); } invalidate(); }

        private void outlines(Works works, ZonedDateTime when, boolean dim, String say) { if (plate == null) plate = new Plate(HOLE, DATE); plate.draw(width(), height(), when, dim, say); }

        @Override public void onDestroy() { rest(); if (scene != null) { used.back(scene); scene = null; } if (diary != null) diary.closed(seen); super.onDestroy(); }
    }

    /** The plain lines, put on the glass as one picture. They use nothing of what the face needs, so they are there when that is not ready or has failed. */
    static final class Plate {
        private static final String POINT = "attribute vec2 aAt; varying vec2 vAt; void main(){ vAt=vec2(aAt.x*.5+.5,.5-aAt.y*.5); gl_Position=vec4(aAt,0.,1.); }", COLOUR = "precision mediump float; varying vec2 vAt; uniform sampler2D uMap; void main(){ gl_FragColor=texture2D(uMap,vAt); }";
        private final int[] map = new int[1], points = new int[1]; private final int program; private final double hole, date; private Bitmap b; private String shown;

        Plate(double hole, double date) { this.hole = hole; this.date = date; program = GLES30.glCreateProgram(); part(GLES30.GL_VERTEX_SHADER, POINT); part(GLES30.GL_FRAGMENT_SHADER, COLOUR); GLES30.glLinkProgram(program); }

        private void part(int type, String source) { int s = GLES30.glCreateShader(type); GLES30.glShaderSource(s, source); GLES30.glCompileShader(s); GLES30.glAttachShader(program, s); GLES30.glDeleteShader(s); }

        void draw(int w, int h, ZonedDateTime t, boolean dim, String say) {
            GLES30.glBindFramebuffer(GLES30.GL_FRAMEBUFFER, 0); GLES30.glViewport(0, 0, w, h); GLES30.glDisable(GLES30.GL_BLEND); GLES30.glDisable(GLES30.GL_SCISSOR_TEST); GLES30.glDisable(GLES30.GL_DEPTH_TEST); GLES30.glBindVertexArray(0); GLES30.glActiveTexture(GLES30.GL_TEXTURE0);
            if (b == null || b.getWidth() != w || b.getHeight() != h) { b = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888); shown = null; }
            if (map[0] == 0) { GLES30.glGenTextures(1, map, 0); ByteBuffer d = ByteBuffer.allocateDirect(32).order(ByteOrder.nativeOrder()); for (float v : new float[]{-1, -1, 1, -1, -1, 1, 1, 1}) d.putFloat(v); d.flip(); GLES30.glGenBuffers(1, points, 0); GLES30.glBindBuffer(GLES30.GL_ARRAY_BUFFER, points[0]); GLES30.glBufferData(GLES30.GL_ARRAY_BUFFER, 32, d, GLES30.GL_STATIC_DRAW); }
            String k = t.toEpochSecond() / 60 + (dim ? "d" : "l") + t.getOffset() + (dim ? null : say); GLES30.glBindTexture(GLES30.GL_TEXTURE_2D, map[0]);
            if (!k.equals(shown)) { shown = k; Spare.paint(new Canvas(b), hole, date, w, h, t, dim, say); GLES30.glTexParameteri(GLES30.GL_TEXTURE_2D, GLES30.GL_TEXTURE_MIN_FILTER, GLES30.GL_LINEAR); GLES30.glTexParameteri(GLES30.GL_TEXTURE_2D, GLES30.GL_TEXTURE_WRAP_S, GLES30.GL_CLAMP_TO_EDGE); GLES30.glTexParameteri(GLES30.GL_TEXTURE_2D, GLES30.GL_TEXTURE_WRAP_T, GLES30.GL_CLAMP_TO_EDGE); GLUtils.texImage2D(GLES30.GL_TEXTURE_2D, 0, b, 0); }
            int at = GLES30.glGetAttribLocation(program, "aAt"); GLES30.glUseProgram(program); GLES30.glUniform1i(GLES30.glGetUniformLocation(program, "uMap"), 0); GLES30.glBindBuffer(GLES30.GL_ARRAY_BUFFER, points[0]); GLES30.glEnableVertexAttribArray(at); GLES30.glVertexAttribPointer(at, 2, GLES30.GL_FLOAT, false, 8, 0); GLES30.glDrawArrays(GLES30.GL_TRIANGLE_STRIP, 0, 4); GLES30.glDisableVertexAttribArray(at);
        }
    }
}
