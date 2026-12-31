package com.chandra.prithvi;

import android.hardware.Sensor;
import android.hardware.SensorEvent;
import android.hardware.SensorEventListener;
import android.hardware.SensorManager;
import android.os.Handler;
import android.view.Surface;

/** Feels how the wrist tilts, against the way it was being held a moment ago. */
final class Tilt implements SensorEventListener {
    /** The most it ever says, in degrees; how fast a new way of holding the wrist becomes the ordinary one, in seconds; the same just after waking, and for how long. */
    private static final double MOST = 22, CALM = 2.5, RAISING = .15, RAISED = .4, SMOOTH = .06;
    private final SensorManager manager; private final Sensor sensor; private final boolean rough;
    /** Which way is up, along the right edge, the top edge and out of the glass. */
    private double x, y, z; private double right, top, restRight, restTop, age; private boolean heard; private long last; private int turned;

    Tilt(SensorManager manager) {
        this.manager = manager; Sensor s = manager == null ? null : manager.getDefaultSensor(Sensor.TYPE_GRAVITY); boolean none = s == null; if (none && manager != null) s = manager.getDefaultSensor(Sensor.TYPE_ACCELEROMETER); sensor = s; rough = none && s != null;
    }

    void start(Handler handler) { heard = false; last = 0; if (sensor != null) manager.registerListener(this, sensor, SensorManager.SENSOR_DELAY_GAME, 0, handler); }

    void stop() { if (manager != null) manager.unregisterListener(this); heard = false; }

    /** Watches can be set up for either wrist, which turns the picture upside down. */
    void screen(int rotation) { turned = rotation; }

    @Override public void onSensorChanged(SensorEvent e) { double dt = last == 0 ? 0 : (e.timestamp - last) / 1e9; last = e.timestamp; feel(e.values[0], e.values[1], e.values[2], dt); }

    @Override public void onAccuracyChanged(Sensor s, int accuracy) { }

    /** Takes in one reading. dt is the time since the one before, in seconds. */
    void feel(double ax, double ay, double az, double dt) {
        dt = Math.min(Math.max(dt, 0), .25); double k = heard && rough ? 1 - Math.exp(-dt / SMOOTH) : 1, bx = x + (ax - x) * k, by = y + (ay - y) * k, bz = z + (az - z) * k, g = Math.sqrt(bx * bx + by * by + bz * bz); if (!(g < 1000)) return;      // not a number
        x = bx; y = by; z = bz; if (g < 2) return;      // falling: there is no down
        right = Math.toDegrees(Math.asin(-x / g)); top = Math.toDegrees(Math.asin(-y / g)); if (!heard) { heard = true; age = 0; restRight = right; restTop = top; return; }
        k = 1 - Math.exp(-dt / (age < RAISED ? RAISING : CALM)); age += dt; restRight += (right - restRight) * k; restTop += (top - restTop) * k;
    }

    /** How far the right side of the picture is down, in degrees. */
    double right() { return turned == Surface.ROTATION_90 ? leanTop() : turned == Surface.ROTATION_180 ? -leanRight() : turned == Surface.ROTATION_270 ? -leanTop() : leanRight(); }

    /** How far the top of the picture is down, in degrees. */
    double top() { return turned == Surface.ROTATION_90 ? -leanRight() : turned == Surface.ROTATION_180 ? -leanTop() : turned == Surface.ROTATION_270 ? leanRight() : leanTop(); }

    private double leanRight() { return heard ? soft(right - restRight) : 0; }

    private double leanTop() { return heard ? soft(top - restTop) : 0; }

    private static double soft(double d) { return MOST * Math.tanh(d / MOST); }
}
