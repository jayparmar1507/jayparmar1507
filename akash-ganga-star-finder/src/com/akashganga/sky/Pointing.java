package com.akashganga.sky;

import android.hardware.GeomagneticField;
import android.hardware.Sensor;
import android.hardware.SensorEvent;
import android.hardware.SensorEventListener;
import android.hardware.SensorManager;
import android.os.Handler;
import android.view.Surface;

/** Knows which way the watch points. Uses the watch's own fused compass, gyroscope and gravity sensor. */
final class Pointing implements SensorEventListener {
    private final SensorManager manager; private final Sensor sensor;
    private final float[] matrix = new float[9]; private float[] four = new float[4];
    private double north, east; private int turned; private boolean heard; private volatile double doubt; private volatile int accuracy = SensorManager.SENSOR_STATUS_ACCURACY_HIGH;
    /** Watch axes in the world (east, north, up): right edge, top edge, out of the glass. */
    private final double[] right = {1, 0, 0}, top = {0, 1, 0}, out = {0, 0, 1};
    /** True while the glass faces the sky, false when the watch is held up and looked through. */
    private boolean above = true; private double[] held; private double swap;

    Pointing(SensorManager manager) {
        this.manager = manager; Sensor s = manager == null ? null : manager.getDefaultSensor(Sensor.TYPE_ROTATION_VECTOR);
        if (s == null && manager != null) s = manager.getDefaultSensor(Sensor.TYPE_GEOMAGNETIC_ROTATION_VECTOR); sensor = s; place(0, 0, 0, 0);
    }

    boolean able() { return sensor != null; }

    void start(Handler handler) { if (sensor != null) manager.registerListener(this, sensor, SensorManager.SENSOR_DELAY_GAME, 0, handler); }

    void stop() { if (manager != null) manager.unregisterListener(this); synchronized (this) { heard = false; } }

    /** The compass shows magnetic north; this turns it to true north for the place where the watch is. */
    void place(double latitude, double longitude, double altitude, long when) {
        double d = when == 0 ? 0 : new GeomagneticField((float) latitude, (float) longitude, (float) altitude, when).getDeclination() * Astro.RAD; synchronized (this) { north = Math.cos(d); east = Math.sin(d); }
    }

    /** Watches can be set up for either wrist, which turns the picture upside down. */
    synchronized void screen(int rotation) { turned = rotation; }

    @Override public void onSensorChanged(SensorEvent e) {
        int n = Math.min(4, e.values.length); if (n < 3) return; float[] v = n == 4 ? four : (four = new float[3]); System.arraycopy(e.values, 0, v, 0, n);
        if (e.values.length > 4 && e.values[4] > 0) doubt = e.values[4] / Astro.RAD; SensorManager.getRotationMatrixFromVector(matrix, v); accept(matrix);
    }

    synchronized void accept(float[] m) { if (!heard) { held = null; calm = null; } axis(right, m, 0); axis(top, m, 1); axis(out, m, 2); heard = true; }

    private void axis(double[] o, float[] m, int i) { double x = m[i], y = m[3 + i]; o[0] = x * north + y * east; o[1] = y * north - x * east; o[2] = m[6 + i]; }

    @Override public void onAccuracyChanged(Sensor s, int a) { accuracy = a; }

    /** Whether the compass itself says it needs setting. */
    boolean unsure() { return accuracy == SensorManager.SENSOR_STATUS_UNRELIABLE || accuracy == SensorManager.SENSOR_STATUS_ACCURACY_LOW || doubt > 35; }

    synchronized boolean heard() { return heard; }

    /** 1 when the picture and the wrist move the same way, -1 when the watch is looked down on. */
    synchronized double hand() { return above ? -1 : 1; }

    /** Smoothed view: rows right, up, forward. Steady when the wrist is still, quick when it moves. */
    synchronized double[] view(double dt) {
        double[] x = right, y = top; if (turned == Surface.ROTATION_180) { x = minus(right); y = minus(top); } else if (turned == Surface.ROTATION_90) { x = top; y = minus(right); } else if (turned == Surface.ROTATION_270) { x = minus(top); y = right; }
        boolean was = above; if (above && out[2] < -.14) above = false; else if (!above && out[2] > .14) above = true; if (was != above) swap = .7;
        double[] f = above ? out : minus(out), r = above ? minus(x) : x, goal = Astro.rotation(new double[]{r[0], r[1], r[2], y[0], y[1], y[2], f[0], f[1], f[2]});
        if (held == null || !heard) held = goal; else { double far = Astro.between(held, goal), rate = 5 + Math.min(far * 1.6, 17); if (swap > 0) { swap -= dt; rate = Math.min(rate, 7); } held = Astro.mix(held, goal, 1 - Math.exp(-dt * rate)); }
        return Astro.view(held);
    }

    private double[] calm; private double leanX, leanY;

    /** How the wrist has just tilted, -1 to 1 to the right and up, settling back to nothing: moves the layers of the dial against each other. */
    synchronized double[] lean(double dt) {
        if (!heard) return new double[]{0, 0}; if (calm == null) calm = out.clone(); double k = 1 - Math.exp(-dt / 2.4), s = turned == Surface.ROTATION_180 ? -1 : 1; for (int i = 0; i < 3; i++) calm[i] += (out[i] - calm[i]) * k;
        double[] d = {out[0] - calm[0], out[1] - calm[1], out[2] - calm[2]}; double q = 1 - Math.exp(-dt * 11); leanX += (Astro.clamp(-2.2 * s * Astro.dot(d, right), -1, 1) - leanX) * q; leanY += (Astro.clamp(-2.2 * s * Astro.dot(d, top), -1, 1) - leanY) * q; return new double[]{leanX, leanY};
    }

    private static double[] minus(double[] a) { return new double[]{-a[0], -a[1], -a[2]}; }
}
