package com.akashganga.sky;

import android.content.Context;
import android.content.Intent;
import android.hardware.SensorManager;
import android.hardware.display.DisplayManager;
import android.opengl.EGL14;
import android.opengl.GLES30;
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
import java.time.ZonedDateTime;
import kotlin.Unit;
import kotlin.coroutines.Continuation;

/** The watch face: the Akash Ganga watch, which fades away when a star is found above it and comes back after a while. */
public final class LiveFace extends WatchFaceService {
    @Override protected Object createWatchFace(SurfaceHolder holder, WatchState state, ComplicationSlotsManager slots, CurrentUserStyleRepository style, Continuation<? super WatchFace> next) {
        Painter p; try { p = new Painter(this, holder, style, state); } catch (Renderer.GlesRenderer.GlesException e) { throw new IllegalStateException(e); } return new WatchFace(WatchFaceType.ANALOG, p).setTapListener(p);
    }

    /** Programs, pictures and stars, made once and used by the face on the wrist and by its picture in the list of faces. */
    static final class Works implements Renderer.SharedAssets {
        final Scene scene;
        Works(Context c) { try { Album a = new Album(c.getAssets()); a.unpack(); Catalog sky = new Catalog(a); scene = new Scene(sky, new Finder(sky, null), new Gfx(a, a), a); scene.load(); } catch (IOException e) { throw new IllegalStateException(e); } }
        @Override public void onDestroy() { }
    }

    static final class Painter extends Renderer.GlesRenderer2<Works> implements WatchFace.TapListener, Place.Moved {
        private static final int[] COLOURS = {EGL14.EGL_RENDERABLE_TYPE, 0x40, EGL14.EGL_RED_SIZE, 8, EGL14.EGL_GREEN_SIZE, 8, EGL14.EGL_BLUE_SIZE, 8, EGL14.EGL_ALPHA_SIZE, 8, EGL14.EGL_NONE}, PLAIN = {EGL14.EGL_NONE}, THREE = {EGL14.EGL_CONTEXT_CLIENT_VERSION, 3, EGL14.EGL_NONE};
        private static final long SLOW = 33, QUICK = 16, SELDOM = 600000;
        private final Context context; private final WatchState state; private final Handler main = new Handler(Looper.getMainLooper()); final Pointing pointing; final Place place; Scene scene;
        private int width, height; private long last, asked = -SELDOM; private boolean awake, told; private volatile double latitude = 20, longitude = 78;
        /** Stops the compass when the face is no longer being drawn, whatever the reason. */
        private final Runnable idle = new Runnable() { @Override public void run() { if (SystemClock.elapsedRealtimeNanos() - last > 1400000000L) rest(); else main.postDelayed(this, 1500); } }, enough = new Runnable() { @Override public void run() { place.stop(); } };

        Painter(Context context, SurfaceHolder holder, CurrentUserStyleRepository style, WatchState state) throws GlesException {
            super(holder, style, state, SLOW, COLOURS, PLAIN, THREE); this.context = context; this.state = state;
            pointing = new Pointing((SensorManager) context.getSystemService(Context.SENSOR_SERVICE)); place = new Place(context, this);
        }

        @Override protected Object createSharedAssets(Continuation<? super Works> next) { return new Works(context); }

        @Override public Object onUiThreadGlSurfaceCreated(int w, int h, Continuation<? super Unit> next) { width = w; height = h; if (scene != null) scene.size(w, h); return Unit.INSTANCE; }

        @Override public void render(ZonedDateTime when, Works works) {
            if (scene == null) { scene = new Scene(works.scene, new Finder(works.scene.sky, new Buzz(context))); scene.attach(); scene.size(width > 0 ? width : getScreenBounds().width(), height > 0 ? height : getScreenBounds().height()); place.guess(works.scene.sky.places); }
            long utc = when.toInstant().toEpochMilli(), local = utc + when.getOffset().getTotalSeconds() * 1000L; boolean dim = getRenderParameters().getDrawMode() == DrawMode.AMBIENT;
            if (state.isHeadless() || Math.abs(utc - System.currentTimeMillis()) > 5000) scene.still(utc, local, latitude, longitude, dim);
            else if (dim) { rest(); scene.ambient(utc, local, latitude, longitude); }
            else live(utc, local);
            GLES30.glColorMask(false, false, false, true); GLES30.glClearColor(0, 0, 0, 1); GLES30.glClear(GLES30.GL_COLOR_BUFFER_BIT); GLES30.glColorMask(true, true, true, true);
        }

        @Override public void renderHighlightLayer(ZonedDateTime when, Works works) { GLES30.glClearColor(0, 0, 0, 0); GLES30.glClear(GLES30.GL_COLOR_BUFFER_BIT); }

        private void live(long utc, long local) {
            long now = SystemClock.elapsedRealtimeNanos(); if (!awake) wake(); double dt = last == 0 ? .016 : Math.min(.1, (now - last) / 1e9); last = now;
            double[] view = pointing.view(dt); scene.lean = pointing.lean(dt); scene.stage.live = pointing.heard(); scene.draw(dt, utc, local, view, pointing.hand(), latitude, longitude);
            if (!told && scene.stage.state == Stage.SKY && scene.finder.focus == null && !place.allowed() && !place.offered()) { told = true; scene.say("Touch me once", "I will find your place", 5); }
            setInteractiveDrawModeUpdateDelayMillis(scene.busy() ? QUICK : SLOW);
        }

        /** The wrist has come up: the watch is there at once, the compass starts, and the place is looked at again. */
        private void wake() {
            awake = true; last = 0; scene.wake(); scene.h24 = DateFormat.is24HourFormat(context); DisplayManager d = (DisplayManager) context.getSystemService(Context.DISPLAY_SERVICE); Display s = d == null ? null : d.getDisplay(Display.DEFAULT_DISPLAY); pointing.screen(s == null ? Surface.ROTATION_0 : s.getRotation());
            pointing.start(main); place.guess(scene.sky.places); if (place.old() && SystemClock.elapsedRealtime() - asked >= SELDOM) { asked = SystemClock.elapsedRealtime(); place.start(); main.postDelayed(enough, 20000); } main.removeCallbacks(idle); main.postDelayed(idle, 1500);
        }

        private void rest() { if (!awake) return; awake = false; pointing.stop(); place.stop(); main.removeCallbacks(idle); main.removeCallbacks(enough); }

        @Override public void onTapEvent(int type, TapEvent tap, ComplicationSlot slot) {
            if (type != TapType.UP || scene == null) return;
            if (!place.allowed() && !place.offered()) { place.offer(); try { context.startActivity(new Intent(context, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); return; } catch (RuntimeException e) { /* the sky opens here instead */ } }
            if (!scene.stage.tap()) scene.finder.next(1); invalidate();
        }

        @Override public void moved(double lat, double lon, double altitude, boolean measured) { latitude = lat; longitude = lon; pointing.place(lat, lon, altitude, System.currentTimeMillis()); }

        @Override public void onDestroy() { rest(); super.onDestroy(); }
    }
}
