package com.para.silver;

import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Rect;
import android.graphics.Typeface;
import android.opengl.EGL14;
import android.opengl.EGLConfig;
import android.opengl.EGLContext;
import android.opengl.EGLDisplay;
import android.opengl.EGLSurface;
import android.os.SystemClock;
import android.text.format.DateFormat;
import android.view.SurfaceHolder;
import androidx.wear.watchface.CanvasType;
import androidx.wear.watchface.DrawMode;
import androidx.wear.watchface.Renderer;
import androidx.wear.watchface.WatchState;
import androidx.wear.watchface.style.CurrentUserStyleRepository;
import java.time.ZonedDateTime;
import kotlin.coroutines.Continuation;

/** What the watch shows if the silver cannot be drawn: the time, and the reason in small letters. The glass is never left black without a word. */
final class Spare {
    static final int[] COLOURS = {EGL14.EGL_RENDERABLE_TYPE, 0x40, EGL14.EGL_SURFACE_TYPE, EGL14.EGL_WINDOW_BIT | EGL14.EGL_PBUFFER_BIT, EGL14.EGL_RED_SIZE, 8, EGL14.EGL_GREEN_SIZE, 8, EGL14.EGL_BLUE_SIZE, 8, EGL14.EGL_ALPHA_SIZE, 8, EGL14.EGL_NONE}, THREE = {EGL14.EGL_CONTEXT_CLIENT_VERSION, 3, EGL14.EGL_NONE}, DOT = {EGL14.EGL_WIDTH, 1, EGL14.EGL_HEIGHT, 1, EGL14.EGL_NONE};

    private Spare() { }

    /** Tries what the silver needs from the graphics chip: two drawing contexts of version 3 that share their pictures. Null when all is well. */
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

    /** Remembers how far a start came, over a crash too, so the third start in a row that dies shows this face instead of dying again. */
    static final class Diary {
        private final SharedPreferences p; private final long begun = SystemClock.elapsedRealtime(); private boolean done;
        Diary(Context c) { p = c.createDeviceProtectedStorageContext().getSharedPreferences("start", Context.MODE_PRIVATE); }
        /** Null for an ordinary start, or where the last ones ended. */
        String begin() { int tries = p.getInt("tries", 0); String at = p.getString("at", "the start"); if (tries >= 2) { p.edit().clear().commit(); done = true; return "stopped at " + at; } p.edit().putInt("tries", tries + 1).putString("at", "the start").commit(); return null; }
        void at(String step) { if (!done) p.edit().putString("at", step).commit(); }
        void good() { if (!done) { done = true; p.edit().clear().apply(); } }
        /** Put away in good order: only a long wait without a picture counts against it. */
        void closed(boolean seen) { if (seen || age() < 8) good(); }
        /** Seconds since this start. */
        double age() { return (SystemClock.elapsedRealtime() - begun) / 1000.; }
    }

    static void paint(Canvas c, int w, int h, ZonedDateTime t, boolean dim, boolean h24, String why) {
        float u = Math.min(w, h) / 450f; Paint p = new Paint(Paint.ANTI_ALIAS_FLAG); p.setTextAlign(Paint.Align.CENTER); c.drawColor(0xff000000); int hour = h24 ? t.getHour() : (t.getHour() + 11) % 12 + 1;
        p.setTypeface(Typeface.create("sans-serif-light", Typeface.NORMAL)); p.setTextSize(120 * u); p.setColor(dim ? 0xff878d96 : 0xffe6eaf0); c.drawText(hour + ":" + (t.getMinute() < 10 ? "0" : "") + t.getMinute(), w / 2f, h / 2f + 20 * u, p);
        p.setTypeface(Typeface.create("sans-serif", Typeface.NORMAL)); p.setTextSize(26 * u); p.setColor(dim ? 0xff66738a : 0xffa8bfe6); c.drawText(t.getDayOfMonth() + " " + new java.text.DateFormatSymbols().getMonths()[t.getMonthValue() - 1], w / 2f, h / 2f - 105 * u, p); if (dim) return;
        p.setTextSize(20 * u); p.setColor(0xff98a2b3); c.drawText("The silver could not start", w / 2f, h / 2f + 75 * u, p); p.setTextSize(17 * u); String s = why; for (int i = 0; i < 4 && s.length() > 0; i++) { int n = Math.max(1, p.breakText(s, true, (340 - 45 * i) * u, null)), space = n < s.length() ? s.lastIndexOf(' ', n) : -1; if (space > n / 2) n = space; c.drawText(s.substring(0, n), w / 2f, h / 2f + (103 + 22 * i) * u, p); s = s.substring(n).trim(); }
    }

    static final class None implements Renderer.SharedAssets { @Override public void onDestroy() { } }

    /** The plain face, drawn without the graphics chip's help. */
    static final class Plain extends Renderer.CanvasRenderer2<None> {
        private final Context context; private final String why;
        Plain(Context context, SurfaceHolder holder, CurrentUserStyleRepository style, WatchState state, String why) { super(holder, style, state, CanvasType.HARDWARE, 1000, false); this.context = context; this.why = why; }
        @Override protected Object createSharedAssets(Continuation<? super None> next) { return new None(); }
        @Override public void render(Canvas c, Rect r, ZonedDateTime t, None n) { paint(c, r.width(), r.height(), t, getRenderParameters().getDrawMode() == DrawMode.AMBIENT, DateFormat.is24HourFormat(context), why); }
        @Override public void renderHighlightLayer(Canvas c, Rect r, ZonedDateTime t, None n) { c.drawColor(0); }
    }
}
