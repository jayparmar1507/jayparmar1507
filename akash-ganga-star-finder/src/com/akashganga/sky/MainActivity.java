package com.akashganga.sky;

import android.Manifest;
import android.app.Activity;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.hardware.SensorManager;
import android.opengl.GLSurfaceView;
import android.opengl.GLUtils;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.view.GestureDetector;
import android.view.InputDevice;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowManager;
import java.io.IOException;
import java.io.InputStream;
import java.util.HashMap;
import java.util.Map;
import javax.microedition.khronos.egl.EGLConfig;
import javax.microedition.khronos.opengles.GL10;

/** Star finder: hold the watch towards the sky and the star above it steps forward. */
public final class MainActivity extends Activity implements GLSurfaceView.Renderer, Place.Moved, Catalog.Files, Gfx.Pictures, Finder.Touch {
    private static final long AWAKE = 60000, LONGEST = 300000;
    private final Handler main = new Handler(Looper.getMainLooper());
    GLSurfaceView surface; Pointing pointing; Place place; Scene scene; Finder finder; Catalog sky;
    private volatile double latitude, longitude; private volatile boolean measured, moving; private long last, lit; private float wheel; private boolean asked; private double unsure, spoke; private double[] before; private boolean greeted, placed; private int reminded; private long used; private final Map<String, Bitmap> decoded = new HashMap<String, Bitmap>(); private String busy = "";
    private final Runnable dim = new Runnable() { @Override public void run() { if (SystemClock.elapsedRealtime() - lit >= AWAKE) getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON); else main.postDelayed(this, 10000); } };

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state); asked = state != null && state.getBoolean("asked");
        try { sky = new Catalog(this); finder = new Finder(sky, this); scene = new Scene(sky, finder, new Gfx(this, this)); } catch (IOException e) { throw new IllegalStateException(e); }
        pointing = new Pointing((SensorManager) getSystemService(Context.SENSOR_SERVICE)); place = new Place(this, this); place.guess(sky.places); unpack();
        final GestureDetector taps = new GestureDetector(this, new GestureDetector.SimpleOnGestureListener() {
            @Override public boolean onDown(MotionEvent e) { return true; }
            @Override public boolean onSingleTapUp(MotionEvent e) { choose(1); return true; }
        });
        surface = new GLSurfaceView(this); surface.setEGLContextClientVersion(3); surface.setEGLConfigChooser(8, 8, 8, 0, 0, 0); surface.setPreserveEGLContextOnPause(true); surface.setRenderer(this); surface.setRenderMode(GLSurfaceView.RENDERMODE_CONTINUOUSLY);
        surface.setOnTouchListener(new View.OnTouchListener() { @Override public boolean onTouch(View v, MotionEvent e) { used = SystemClock.elapsedRealtime(); awake(); return taps.onTouchEvent(e); } });
        surface.setFocusable(true); surface.setFocusableInTouchMode(true); surface.setContentDescription(getString(R.string.about_picture)); setContentView(surface); surface.requestFocus();
    }

    @Override protected void onSaveInstanceState(Bundle out) { super.onSaveInstanceState(out); out.putBoolean("asked", asked); }

    @Override protected void onResume() {
        super.onResume(); used = SystemClock.elapsedRealtime(); awake(); last = 0; pointing.screen(getWindowManager().getDefaultDisplay().getRotation()); pointing.start(main); surface.onResume();
        if (place.allowed()) place.start(); else if (!asked) { asked = true; requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION}, 1); }
    }

    @Override protected void onPause() { surface.onPause(); pointing.stop(); place.stop(); main.removeCallbacks(dim); super.onPause(); }

    @Override public void onRequestPermissionsResult(int code, String[] names, int[] results) { super.onRequestPermissionsResult(code, names, results); if (place.allowed()) place.start(); }

    /** Turning the bezel walks through what is up now, both ways. */
    @Override public boolean onGenericMotionEvent(MotionEvent e) {
        if (e.getAction() != MotionEvent.ACTION_SCROLL || !e.isFromSource(InputDevice.SOURCE_ROTARY_ENCODER)) return super.onGenericMotionEvent(e);
        wheel += -e.getAxisValue(MotionEvent.AXIS_SCROLL); if (Math.abs(wheel) >= 1) { choose(wheel > 0 ? 1 : -1); wheel = 0; } used = SystemClock.elapsedRealtime(); awake(); return true;
    }

    void choose(final int step) { surface.queueEvent(new Runnable() { @Override public void run() { finder.next(step); } }); }

    /** The screen stays on while the watch is being moved about the sky, for five minutes at most after the last touch. */
    private void awake() { lit = SystemClock.elapsedRealtime(); if (lit - used > LONGEST) return; getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON); main.removeCallbacks(dim); main.postDelayed(dim, AWAKE); }

    // ---- drawing thread ----

    @Override public void onSurfaceCreated(GL10 gl, EGLConfig config) { scene.begin(); }

    @Override public void onSurfaceChanged(GL10 gl, int w, int h) { scene.size(w, h); }

    @Override public void onDrawFrame(GL10 gl) {
        long now = SystemClock.elapsedRealtimeNanos(); double dt = last == 0 ? .016 : Math.min(.1, (now - last) / 1e9); last = now; double[] view = pointing.view(dt); talk(dt, view); scene.draw(dt, System.currentTimeMillis(), view, pointing.hand(), latitude, longitude);
    }

    /** Short words of help: how to hold the watch, and when the compass wants setting. */
    private void talk(double dt, double[] view) {
        double[] q = Astro.rotation(view); if (before == null || Astro.between(before, q) > 6) { before = q; if (!moving) { moving = true; main.post(new Runnable() { @Override public void run() { moving = false; awake(); } }); } }
        spoke += dt; if (!pointing.able()) { if (spoke > 2 && !greeted) { greeted = true; scene.say("No compass found", "Tap to tour the sky", 8); } return; }
        if (!greeted && spoke > 2.2) { greeted = true; scene.say("Point me at the sky", measured ? "Your sky, right now" : "Finding your place", 3.6); placed = measured; }
        if (greeted && measured && !placed && spoke > 6.5) { placed = true; scene.say("Place found", "This is your exact sky", 3); }
        unsure = pointing.unsure() ? unsure + dt : 0; if (unsure > 4 && spoke > 25 && reminded < 2) { reminded++; spoke = 3; scene.say("Compass needs setting", "Draw an 8 in the air", 6); }
    }

    // ---- what the rest of the app asks for ----

    @Override public void moved(double lat, double lon, double altitude, boolean real) { latitude = lat; longitude = lon; measured = real; if (pointing != null) pointing.place(lat, lon, altitude, System.currentTimeMillis()); }

    @Override public InputStream open(String name) throws IOException { return getAssets().open(name); }

    /** Pictures are unpacked beside the drawing, so nothing stutters when a planet steps forward for the first time. */
    private void unpack() {
        new Thread("pictures") { @Override public void run() {
            for (String f : Gfx.ALL) { synchronized (decoded) { busy = f; } Bitmap b = null; try { b = decode(f); } catch (IOException | OutOfMemoryError e) { /* tried again when it is needed */ } synchronized (decoded) { busy = ""; if (b != null) decoded.put(f, b); decoded.notifyAll(); } }
        } }.start();
    }

    @Override public boolean ready(String file) { synchronized (decoded) { return decoded.containsKey(file); } }

    private Bitmap decode(String file) throws IOException {
        BitmapFactory.Options o = new BitmapFactory.Options(); o.inPremultiplied = false; o.inScaled = false; o.inPreferredConfig = Bitmap.Config.ARGB_8888; InputStream in = open(file);
        try { Bitmap b = BitmapFactory.decodeStream(in, null, o); if (b == null) throw new IOException(file); return b; } finally { in.close(); }
    }

    @Override public void upload(String file) throws IOException {
        Bitmap b; synchronized (decoded) { try { while (busy.equals(file)) decoded.wait(4000); } catch (InterruptedException e) { Thread.currentThread().interrupt(); } b = decoded.remove(file); }
        if (b == null) b = decode(file); GLUtils.texImage2D(android.opengl.GLES20.GL_TEXTURE_2D, 0, b, 0); b.recycle();
    }

    @Override public void tick(boolean strong) {
        Vibrator v = (Vibrator) getSystemService(Context.VIBRATOR_SERVICE); if (v == null || !v.hasVibrator()) return;
        try { v.vibrate(VibrationEffect.createPredefined(strong ? VibrationEffect.EFFECT_CLICK : VibrationEffect.EFFECT_TICK)); } catch (RuntimeException e) { /* a watch without this small buzz still works */ }
    }
}
