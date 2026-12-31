package com.chandra.prithvi;

import android.app.ActivityManager;
import android.app.ApplicationExitInfo;
import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.Rect;
import android.opengl.EGL14;
import android.opengl.EGLConfig;
import android.opengl.EGLContext;
import android.opengl.EGLDisplay;
import android.opengl.EGLSurface;
import android.os.SystemClock;
import android.view.SurfaceHolder;
import androidx.wear.watchface.CanvasType;
import androidx.wear.watchface.DrawMode;
import androidx.wear.watchface.Renderer;
import androidx.wear.watchface.WatchState;
import androidx.wear.watchface.style.CurrentUserStyleRepository;
import java.time.ZonedDateTime;
import java.util.List;
import kotlin.coroutines.Continuation;

/** What the watch shows if the Moon or the Earth cannot be drawn: the hands and marks in plain lines, and the reason in small letters. The glass is never left black without a word. */
final class Spare {
    static final int[] COLOURS = {EGL14.EGL_RENDERABLE_TYPE, 0x40, EGL14.EGL_SURFACE_TYPE, EGL14.EGL_WINDOW_BIT | EGL14.EGL_PBUFFER_BIT, EGL14.EGL_RED_SIZE, 8, EGL14.EGL_GREEN_SIZE, 8, EGL14.EGL_BLUE_SIZE, 8, EGL14.EGL_ALPHA_SIZE, 8, EGL14.EGL_NONE}, THREE = {EGL14.EGL_CONTEXT_CLIENT_VERSION, 3, EGL14.EGL_NONE}, DOT = {EGL14.EGL_WIDTH, 1, EGL14.EGL_HEIGHT, 1, EGL14.EGL_NONE};

    private Spare() { }

    /** Tries what a face needs from the graphics chip: two drawing contexts of version 3 that share their pictures. Null when all is well. */
    static String trouble() {
        EGLDisplay d = EGL14.eglGetDisplay(EGL14.EGL_DEFAULT_DISPLAY); int[] a = new int[1], b = new int[1], n = new int[1]; EGLConfig[] c = new EGLConfig[1]; if (!EGL14.eglInitialize(d, a, 0, b, 0)) return "graphics start " + code();
        if (!EGL14.eglChooseConfig(d, COLOURS, 0, c, 0, 1, n, 0) || n[0] == 0) return "graphics colours " + code();
        EGLContext one = EGL14.eglCreateContext(d, c[0], EGL14.EGL_NO_CONTEXT, THREE, 0); if (none(one)) return "graphics version 3 " + code();
        EGLContext two = EGL14.eglCreateContext(d, c[0], one, THREE, 0); EGLSurface s = EGL14.eglCreatePbufferSurface(d, c[0], DOT, 0); String bad = none(two) ? "graphics sharing " + code() : s == null || s.equals(EGL14.EGL_NO_SURFACE) ? "graphics surface " + code() : EGL14.eglMakeCurrent(d, s, s, two) ? null : "graphics use " + code();
        EGL14.eglMakeCurrent(d, EGL14.EGL_NO_SURFACE, EGL14.EGL_NO_SURFACE, EGL14.EGL_NO_CONTEXT); if (s != null) EGL14.eglDestroySurface(d, s); if (!none(two)) EGL14.eglDestroyContext(d, two); EGL14.eglDestroyContext(d, one); return bad;
    }

    static boolean none(EGLContext c) { return c == null || c.equals(EGL14.EGL_NO_CONTEXT); }

    static String code() { return Integer.toHexString(EGL14.eglGetError()); }

    /** The innermost cause, in one line. */
    static String reason(Throwable e) { while (e.getCause() != null) e = e.getCause(); String m = e.getMessage(); return e.getClass().getSimpleName() + (m == null ? "" : ": " + m.replace('\n', ' ')); }

    /** Remembers how far a start came, over a crash too. The watch starts a face that has died only once more before it goes back to one of its own, so that second start already shows this face, with the reason. */
    static final class Diary {
        private static final java.util.Map<String, Boolean> LISTENING = new java.util.HashMap<String, Boolean>(); private final Context context; private final SharedPreferences p; private final long begun = SystemClock.elapsedRealtime(); private boolean done;

        Diary(Context c, String face) {
            context = c; p = c.createDeviceProtectedStorageContext().getSharedPreferences("beginning " + face, Context.MODE_PRIVATE); if (LISTENING.put(face, true) != null) return; final SharedPreferences notes = p; final Thread.UncaughtExceptionHandler before = Thread.getDefaultUncaughtExceptionHandler();
            Thread.setDefaultUncaughtExceptionHandler(new Thread.UncaughtExceptionHandler() { @Override public void uncaughtException(Thread t, Throwable e) { notes.edit().putString("error", reason(e)).commit(); if (before != null) before.uncaughtException(t, e); } });
        }

        /** Null for an ordinary start, or where and how the last one ended. */
        String begin() {
            int tries = p.getInt("tries", 0); String at = p.getString("at", "the start"), how = tries == 0 ? null : how(p.getLong("when", 0), p.getString("error", null)); if (tries >= 3 || how != null) { p.edit().clear().commit(); done = true; return "stopped at " + at + (how == null ? "" : ": " + how); }
            p.edit().putInt("tries", tries + 1).putString("at", "the start").putLong("when", System.currentTimeMillis()).remove("error").commit(); return null;
        }

        /** How this app ended since then, if it was a fault. A watch also ends apps for want of room, which is none. */
        private String how(long since, String error) {
            if (error != null) return error; try { List<ApplicationExitInfo> l = ((ActivityManager) context.getSystemService(Context.ACTIVITY_SERVICE)).getHistoricalProcessExitReasons(null, 0, 4); for (ApplicationExitInfo i : l) if (i.getTimestamp() >= since) { int r = i.getReason(); String s = r == ApplicationExitInfo.REASON_CRASH ? "crash" : r == ApplicationExitInfo.REASON_CRASH_NATIVE || r == ApplicationExitInfo.REASON_SIGNALED && i.getStatus() != 9 && i.getStatus() != 15 ? "driver crash" : r == ApplicationExitInfo.REASON_ANR ? "no answer" : r == ApplicationExitInfo.REASON_INITIALIZATION_FAILURE ? "no start" : null; if (s != null) return s + " " + i.getStatus() + (i.getDescription() == null ? "" : " " + i.getDescription()); } } catch (RuntimeException e) { /* then it stays unknown */ } return null;
        }

        void at(String step) { if (!done) p.edit().putString("at", step).commit(); }
        void good() { if (!done) { done = true; p.edit().clear().apply(); } }
        /** Put away in good order: only a long wait without a picture counts against it. */
        void closed(boolean seen) { if (seen || age() < 8) good(); }
        /** Seconds since this start. */
        double age() { return (SystemClock.elapsedRealtime() - begun) / 1000.; }
    }

    /** Hands, marks and date in plain lines, and in small letters what is to be said, if anything. hole: how far from the middle the hands begin. date: how far above the middle it stands. */
    static void paint(Canvas c, double hole, double date, int w, int h, ZonedDateTime t, boolean dim, String say) {
        int n = Math.min(w, h); float z = n / 450f; long m = (t.toEpochSecond() + t.getOffset().getTotalSeconds()) / 60; c.drawColor(0xff000000); c.save(); c.translate(w / 2f + (dim ? (float) Math.rint(3 * Math.sin(m * 2.4)) : 0), h / 2f + (dim ? (float) Math.rint(3 * Math.cos(m * 2.4)) : 0)); c.scale(z, z);
        Paint q = new Paint(Paint.ANTI_ALIAS_FLAG); q.setColor(dim ? 0xff6d7784 : 0xff8f9aaa); for (int i = 0; i < 12; i++) { c.save(); c.rotate(i * 30); if (i == 0) { c.drawRect(-6.5f, -205, -2, -180, q); c.drawRect(2, -205, 6.5f, -180, q); } else if (i % 3 == 0) c.drawRect(-1.9f, -205, 1.9f, -180, q); else c.drawRect(-2.6f, -196, 2.6f, -181, q); c.restore(); }
        q.setTextAlign(Paint.Align.CENTER); q.setTextSize(17); q.setFakeBoldText(true); c.drawText(String.valueOf(t.getDayOfMonth()), 0, (float) -date + 6, q); q.setStyle(Paint.Style.STROKE); q.setStrokeWidth(1.6f); q.setStrokeJoin(Paint.Join.ROUND);
        double minute = t.getMinute() + t.getSecond() / 60., hour = t.getHour() % 12 + minute / 60; hand(c, q, hour * 30, hole, hole > 0 ? 118 : 108, 5.5); hand(c, q, minute * 6, hole, hole > 0 ? 170 : 160, 4.6); if (hole <= 0) c.drawCircle(0, 0, 7, q); c.restore(); if (dim || say == null) return;
        float u = n / 450f; Paint p = new Paint(Paint.ANTI_ALIAS_FLAG); p.setTextAlign(Paint.Align.CENTER); p.setTextSize(17 * u); String s = say; for (int i = 0; i < 6 && s.length() > 0; i++) { int k = Math.max(1, p.breakText(s, true, (330 - 12 * i) * u, null)), space = k < s.length() ? s.lastIndexOf(' ', k) : -1; if (space > k / 2) k = space; String line = s.substring(0, k); float half = p.measureText(line) / 2 + 5 * u, y = h / 2f + (38 + 21 * i) * u; p.setColor(0xd0000000); c.drawRect(w / 2f - half, y - 17 * u, w / 2f + half, y + 5 * u, p); p.setColor(0xffa9b4c6); c.drawText(line, w / 2f, y, p); s = s.substring(k).trim(); }
    }

    private static void hand(Canvas c, Paint q, double degrees, double from, double to, double wide) { Path p = new Path(); float a = (float) -from, b = (float) -to, w = (float) wide; p.moveTo(-w * .8f, a); p.lineTo(-w, a + (b - a) * .45f); p.lineTo(0, b); p.lineTo(w, a + (b - a) * .45f); p.lineTo(w * .8f, a); p.close(); c.save(); c.rotate((float) degrees); q.setColor(0xff000000); q.setStyle(Paint.Style.FILL); c.drawPath(p, q); q.setColor(0xff8f9aaa); q.setStyle(Paint.Style.STROKE); c.drawPath(p, q); c.restore(); }

    static final class None implements Renderer.SharedAssets { @Override public void onDestroy() { } }

    /** The face in plain lines, drawn without the graphics chip's help. */
    static final class Plain extends Renderer.CanvasRenderer2<None> {
        private final double hole, date; private final String why;
        Plain(double hole, double date, SurfaceHolder holder, CurrentUserStyleRepository style, WatchState state, String why) { super(holder, style, state, CanvasType.HARDWARE, 1000, false); this.why = why; this.hole = hole; this.date = date; }
        @Override protected Object createSharedAssets(Continuation<? super None> next) { return new None(); }
        @Override public void render(Canvas c, Rect r, ZonedDateTime t, None n) { paint(c, hole, date, r.width(), r.height(), t, getRenderParameters().getDrawMode() == DrawMode.AMBIENT, why); }
        @Override public void renderHighlightLayer(Canvas c, Rect r, ZonedDateTime t, None n) { c.drawColor(0); }
    }
}
