package com.akashganga.sky;

import android.app.Activity;
import android.app.KeyguardManager;
import android.content.Context;
import android.content.Intent;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.view.GestureDetector;
import android.view.InputDevice;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.View;

/**
 * A clear sheet of glass over the watch face while the sky is open. The face goes on drawing underneath and is seen through it.
 * A face never hears the top button: pressed on the watch, it opens the apps. But on any other screen that button brings the watch back,
 * and this sheet is such a screen. So one press while the sky is open closes the sheet, and the face, told of it, brings back its clock.
 */
public final class Cover extends Activity {
    /** The face under the sheet. */
    interface Face {
        /** False once the clock is back, or when the face is not on the glass. */
        boolean showing();
        /** When the last picture was finished, by SystemClock.uptimeMillis. */
        long drawn();
        void touched();
        void turned(int way);
        void clock();
        /** Whether the watch lets the face draw under the sheet. */
        void sheet(boolean works);
    }

    static final long PATIENCE = 900, LOOK = 200;
    private static Face face; private static Cover here; private static long asked = -5000;
    private final Handler main = new Handler(Looper.getMainLooper()); private long since; private float wheel; private boolean done, seen;

    /** Lays the sheet over the face. Nothing is lost if the watch does not allow it: the show runs just the same. */
    static void open(Context c, Face f) {
        if (here != null) return; KeyguardManager k = (KeyguardManager) c.getSystemService(Context.KEYGUARD_SERVICE); if (k != null && k.isKeyguardLocked()) return; face = f; asked = SystemClock.uptimeMillis();
        try { c.startActivity(new Intent(c, Cover.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_NO_ANIMATION | Intent.FLAG_ACTIVITY_EXCLUDE_FROM_RECENTS)); } catch (RuntimeException e) { asked = -5000; }
    }

    /** Takes the sheet away without a word to the face. */
    static void close(Face f) { if (f != face) return; asked = -5000; if (here != null) here.end(); }

    /** True while the sheet lies there, or is on its way. */
    static boolean there() { return here != null || SystemClock.uptimeMillis() - asked < 1500; }

    private final Runnable look = new Runnable() { @Override public void run() {
        if (done) return; if (!face.showing()) { end(); return; }
        if (SystemClock.uptimeMillis() - Math.max(since, face.drawn()) > PATIENCE) { end(); face.sheet(false); return; }
        if (!seen && face.drawn() > since + 500) { seen = true; face.sheet(true); }
        main.postDelayed(this, LOOK);
    } };

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state); overridePendingTransition(0, 0); if (face == null || !face.showing()) { done = true; finish(); return; } here = this;
        final GestureDetector hand = new GestureDetector(this, new GestureDetector.SimpleOnGestureListener() {
            @Override public boolean onDown(MotionEvent e) { return true; }
            @Override public boolean onSingleTapUp(MotionEvent e) { if (!done) face.touched(); return true; }
            @Override public boolean onFling(MotionEvent a, MotionEvent b, float vx, float vy) { leave(); return true; }
        });
        View v = new View(this); v.setOnTouchListener(new View.OnTouchListener() { @Override public boolean onTouch(View w, MotionEvent e) { return hand.onTouchEvent(e); } });
        v.setFocusable(true); v.setFocusableInTouchMode(true); v.setContentDescription(getString(R.string.about_picture)); setContentView(v); v.requestFocus();
    }

    @Override protected void onResume() { super.onResume(); if (done) return; since = SystemClock.uptimeMillis(); main.removeCallbacks(look); main.postDelayed(look, LOOK); }

    /** The top button. */
    @Override protected void onUserLeaveHint() { super.onUserLeaveHint(); leave(); }

    /** The top button again, or something else that has come to the front, or the screen going dark. */
    @Override protected void onPause() { leave(); super.onPause(); }

    /** The lower button. */
    @Override public void onBackPressed() { leave(); }

    @Override public boolean onKeyDown(int key, KeyEvent e) { if (key == KeyEvent.KEYCODE_STEM_PRIMARY || key == KeyEvent.KEYCODE_STEM_1 || key == KeyEvent.KEYCODE_STEM_2 || key == KeyEvent.KEYCODE_STEM_3) { leave(); return true; } return super.onKeyDown(key, e); }

    /** The bezel or crown walks through what is up now, both ways, as in the app. */
    @Override public boolean onGenericMotionEvent(MotionEvent e) {
        if (e.getAction() != MotionEvent.ACTION_SCROLL || !e.isFromSource(InputDevice.SOURCE_ROTARY_ENCODER)) return super.onGenericMotionEvent(e);
        wheel += -e.getAxisValue(MotionEvent.AXIS_SCROLL); if (Math.abs(wheel) >= 1) { if (!done) face.turned(wheel > 0 ? 1 : -1); wheel = 0; } return true;
    }

    /** Back to the clock. */
    private void leave() { if (done) return; end(); face.clock(); }

    private void end() { if (done) return; done = true; asked = -5000; if (here == this) here = null; main.removeCallbacks(look); finish(); overridePendingTransition(0, 0); }

    @Override protected void onDestroy() { if (here == this) here = null; main.removeCallbacksAndMessages(null); super.onDestroy(); }
}
