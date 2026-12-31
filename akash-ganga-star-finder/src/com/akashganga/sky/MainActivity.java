package com.akashganga.sky;

import android.Manifest;
import android.app.Activity;
import android.content.Context;
import android.hardware.SensorManager;
import android.opengl.GLSurfaceView;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.text.format.DateFormat;
import android.view.GestureDetector;
import android.view.InputDevice;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowManager;
import java.io.IOException;
import javax.microedition.khronos.egl.EGLConfig;
import javax.microedition.khronos.opengles.GL10;

/** The same show as an app: the watch, then the sky above it, with the star it points at stepping forward. */
public final class MainActivity extends Activity implements GLSurfaceView.Renderer, Place.Moved {
    private static final long AWAKE = 60000, LONGEST = 300000;
    private final Handler main = new Handler(Looper.getMainLooper());
    GLSurfaceView surface; Pointing pointing; Place place; Scene scene; Finder finder; Catalog sky; Album album;
    private volatile double latitude, longitude; private volatile boolean measured, moving; private long last, lit; private float wheel; private boolean asked, asking; private double unsure, spoke; private double[] before; private boolean greeted, placed; private int reminded; private long used;
    private final Runnable dim = new Runnable() { @Override public void run() { if (SystemClock.elapsedRealtime() - lit >= AWAKE) getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON); else main.postDelayed(this, 10000); } };

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state); asked = state != null && state.getBoolean("asked");
        try { album = new Album(getAssets()); sky = new Catalog(album); finder = new Finder(sky, new Buzz(this)); scene = new Scene(sky, finder, new Gfx(album, album), album); } catch (IOException e) { throw new IllegalStateException(e); }
        pointing = new Pointing((SensorManager) getSystemService(Context.SENSOR_SERVICE)); place = new Place(this, this); place.guess(sky.places); album.unpack(); finder.blind = !pointing.able(); scene.stage.auto = .5; scene.stage.quiet = .5; scene.stage.hold = 11; scene.stage.limit = 14;
        final GestureDetector taps = new GestureDetector(this, new GestureDetector.SimpleOnGestureListener() {
            @Override public boolean onDown(MotionEvent e) { return true; }
            @Override public boolean onSingleTapUp(MotionEvent e) { touched(); return true; }
        });
        surface = new GLSurfaceView(this); surface.setEGLContextClientVersion(3); surface.setEGLConfigChooser(8, 8, 8, 0, 0, 0); surface.setPreserveEGLContextOnPause(true); surface.setRenderer(this); surface.setRenderMode(GLSurfaceView.RENDERMODE_CONTINUOUSLY);
        surface.setOnTouchListener(new View.OnTouchListener() { @Override public boolean onTouch(View v, MotionEvent e) { used = SystemClock.elapsedRealtime(); awake(); return taps.onTouchEvent(e); } });
        surface.setFocusable(true); surface.setFocusableInTouchMode(true); surface.setContentDescription(getString(R.string.about_picture)); setContentView(surface); surface.requestFocus();
    }

    @Override protected void onSaveInstanceState(Bundle out) { super.onSaveInstanceState(out); out.putBoolean("asked", asked); }

    @Override protected void onResume() {
        super.onResume(); used = SystemClock.elapsedRealtime(); awake(); last = 0; pointing.screen(getWindowManager().getDefaultDisplay().getRotation()); pointing.start(main); surface.onResume(); scene.h24 = DateFormat.is24HourFormat(this); surface.queueEvent(new Runnable() { @Override public void run() { scene.wake(); } });
        if (place.allowed()) place.start(); else if (!asked) { asked = asking = true; requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION}, 1); }
    }

    /** Left for good after a few seconds out of sight, so that its pictures do not take up the watch's memory beside those of the face. */
    private final Runnable gone = new Runnable() { @Override public void run() { finish(); } };

    @Override protected void onStart() { super.onStart(); main.removeCallbacks(gone); }

    @Override protected void onStop() { if (!asking) main.postDelayed(gone, 12000); super.onStop(); }

    @Override protected void onDestroy() { main.removeCallbacksAndMessages(null); super.onDestroy(); }

    @Override protected void onPause() { surface.onPause(); pointing.stop(); place.stop(); main.removeCallbacks(dim); super.onPause(); }

    @Override public void onRequestPermissionsResult(int code, String[] names, int[] results) { super.onRequestPermissionsResult(code, names, results); asking = false; if (place.allowed()) place.start(); }

    /** Turning the bezel walks through what is up now, both ways. */
    @Override public boolean onGenericMotionEvent(MotionEvent e) {
        if (e.getAction() != MotionEvent.ACTION_SCROLL || !e.isFromSource(InputDevice.SOURCE_ROTARY_ENCODER)) return super.onGenericMotionEvent(e);
        wheel += -e.getAxisValue(MotionEvent.AXIS_SCROLL); if (Math.abs(wheel) >= 1) { choose(wheel > 0 ? 1 : -1); wheel = 0; } used = SystemClock.elapsedRealtime(); awake(); return true;
    }

    void choose(final int step) { surface.queueEvent(new Runnable() { @Override public void run() { scene.stage.open(); finder.next(step); } }); }

    /** A touch opens the sky when the watch is showing, and leads to the next star or planet when the sky is open. */
    void touched() { surface.queueEvent(new Runnable() { @Override public void run() { if (!scene.stage.tap()) finder.next(1); } }); }

    /** The screen stays on while the watch is being moved about the sky, for five minutes at most after the last touch. */
    private void awake() { lit = SystemClock.elapsedRealtime(); if (lit - used > LONGEST) return; getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON); main.removeCallbacks(dim); main.postDelayed(dim, AWAKE); }

    // ---- drawing thread ----

    @Override public void onSurfaceCreated(GL10 gl, EGLConfig config) { scene.begin(); }

    @Override public void onSurfaceChanged(GL10 gl, int w, int h) { scene.size(w, h); }

    @Override public void onDrawFrame(GL10 gl) {
        long now = SystemClock.elapsedRealtimeNanos(); double dt = last == 0 ? .016 : Math.min(.1, (now - last) / 1e9); last = now; double[] view = pointing.view(dt); talk(dt, view); scene.lean = pointing.lean(dt); scene.stage.live = pointing.heard() || finder.blind; scene.draw(dt, System.currentTimeMillis(), view, pointing.hand(), latitude, longitude);
    }

    /** Short words of help: how to hold the watch, and when the compass wants setting. */
    private void talk(double dt, double[] view) {
        double[] q = Astro.rotation(view); if (before == null || Astro.between(before, q) > 6) { before = q; if (!moving) { moving = true; main.post(new Runnable() { @Override public void run() { moving = false; awake(); } }); } }
        spoke += dt; if (!pointing.able()) { if (spoke > 2 && !greeted) { greeted = true; scene.say("No compass found", "Tap to tour the sky", 8); } return; }
        if (!greeted && spoke > 2.2) { greeted = true; scene.say("Point me at the sky", measured ? "Your sky, right now" : "Finding your place", 3.6); placed = measured; }
        if (greeted && measured && !placed && spoke > 6.5) { placed = true; scene.say("Place found", "This is your exact sky", 3); }
        unsure = pointing.unsure() ? unsure + dt : 0; if (unsure > 4 && spoke > 25 && reminded < 2) { reminded++; spoke = 3; scene.say("Compass needs setting", "Draw an 8 in the air", 6); }
    }

    @Override public void moved(double lat, double lon, double altitude, boolean real) { latitude = lat; longitude = lon; measured = real; if (pointing != null) pointing.place(lat, lon, altitude, System.currentTimeMillis()); }
}
