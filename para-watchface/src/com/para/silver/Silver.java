package com.para.silver;

import java.util.Random;

/** Everything of silver that is not the pool: the hands and hour markers, the drops they are made of when the watch wakes, the drop of the seconds, and the ripples. */
final class Silver {
    static final int BEADS = 48, BLOBS = 64, TAIL = 11, RINGS = 8; private static final double TAU = 2 * Math.PI, DT = 1 / 120.;
    private static final double[] LENGTH = {107, 152}; private static final double[][] FORM = {{4.6, 10.6, 1.6, .56}, {3.7, 8.0, 1.25, .58}};
    /** The running drop and the thread it draws behind it: how far back in degrees, size, how long drawn out. */
    private static final double[][] TRAIL = {{0, 6.1, 1.42}, {4.0, 4.0, 1.55}, {7.0, 3.1, 1.6}, {9.9, 2.5, 1.6}, {12.7, 2.05, 1.5}, {15.6, 2.0, 1.12}, {18.6, 1.55, 1.1}, {21.2, 1.5, 1.05}, {24.1, 1.05, 1}, {26.6, .95, 1}, {29.3, .62, 1}};
    private static final int HOUR = 0, MINUTE = 1, DAY = 2, MARK = 3;
    /** What the shader is given. */
    final float[] blobs = new float[BLOBS * 4], trail = new float[12 * 4], hands = new float[8], forms = new float[8], marks = new float[12], pool = new float[4], pool2 = new float[4], middle = new float[2], rings = new float[RINGS * 4]; int blobCount; float day;
    double age; private double spare, clock; private final Random dice = new Random();
    private final int[] what = new int[BEADS]; private final double[][] at = new double[BEADS][2], to = new double[BEADS][2]; private final double[] size = new double[BEADS], go = new double[BEADS], there = new double[BEADS], spin = new double[BEADS], total = new double[15];
    private final double[] grown = new double[15], growing = new double[15], bend = new double[2], bending = new double[2], mid = new double[2], moving = new double[2]; private final double[][] mode = new double[3][2], swing = new double[3][2]; private final double[][] ring = new double[RINGS][]; private double lastHour = -1, lastMinute = -1;

    static double ease(double a, double b, double v) { return Liquid.ease(a, b, v); }

    /** The drops that lie about are given something to become. Angles in turns. */
    void wake(double hour, double minute) {
        int k = 0; double h = hour * TAU, m = minute * TAU; age = spare = 0; lastHour = lastMinute = -1;
        for (int i = 0; i < 9; i++) k = bead(k, HOUR, h, 12 + 90 * i / 8., 0); for (int i = 0; i < 12; i++) k = bead(k, MINUTE, m, 14 + 130 * i / 11., 0);
        for (int i = 0; i < 12; i++) if (i != 6) for (int j = 0; j < 2; j++) k = bead(k, MARK + i, i * TAU / 12, 160 + 11 * j, i == 0 ? 4.6 * (2 * j - 1) : 0); for (int i = 0; i < 5; i++) { what[k] = DAY; to[k][0] = -10 + 5 * i; to[k++][1] = -169 + 10 * dice.nextDouble(); }
        double[][] lie = new double[BEADS + 11][]; for (int i = 0; i < lie.length; i++) for (int turn = 0; ; turn++) { double q = 176 * Math.sqrt(.01 + .99 * dice.nextDouble()), a = TAU * dice.nextDouble(), x = q * Math.sin(a), y = q * Math.cos(a); boolean ok = true; for (int j = 0; j < i && ok; j++) ok = Math.hypot(x - lie[j][0], y - lie[j][1]) > 17; if (ok || turn > 300) { lie[i] = new double[]{x, y}; break; } }
        java.util.Arrays.fill(total, 0); boolean[] taken = new boolean[lie.length], done = new boolean[BEADS];
        for (int i = 0; i < BEADS; i++) {      // the farthest first, and each from what lies near it, more or less
            int b = -1; for (int j = 0; j < BEADS; j++) if (!done[j] && (b < 0 || Math.hypot(to[j][0], to[j][1]) > Math.hypot(to[b][0], to[b][1]))) b = j; done[b] = true; int best = -1; double low = 1e9; for (int j = 0; j < lie.length; j++) if (!taken[j]) { double d = Math.hypot(lie[j][0] - to[b][0], lie[j][1] - to[b][1]) + 60 * dice.nextDouble(); if (d < low) { low = d; best = j; } }
            taken[best] = true; at[b] = lie[best]; double d = Math.hypot(at[b][0] - to[b][0], at[b][1] - to[b][1]); size[b] = (1.5 + 3.3 * dice.nextDouble()) * (what[b] >= MARK ? .8 : 1); go[b] = .10 + .26 * dice.nextDouble(); there[b] = go[b] + .28 + d / 330 + .10 * dice.nextDouble(); spin[b] = (.35 + .6 * dice.nextDouble()) * (dice.nextDouble() < .85 ? 1 : -.6); total[what[b]] += size[b] * size[b];
        }
        java.util.Arrays.fill(grown, 0); java.util.Arrays.fill(growing, 0); java.util.Arrays.fill(bend, 0); java.util.Arrays.fill(bending, 0); java.util.Arrays.fill(mid, 0); java.util.Arrays.fill(moving, 0); for (int i = 0; i < 3; i++) { java.util.Arrays.fill(mode[i], 0); java.util.Arrays.fill(swing[i], 0); } java.util.Arrays.fill(ring, null);
    }

    private int bead(int k, int w, double angle, double q, double side) { what[k] = w; to[k][0] = q * Math.sin(angle) + side; to[k][1] = q * Math.cos(angle); return k + 1; }

    /** Straight to how it looks when everything has come together. */
    void rest(double hour, double minute) { wake(hour, minute); age = 10; java.util.Arrays.fill(grown, 1); }

    /** Still coming together. */
    boolean busy() { return age < 2.2; }

    /** A ring on the liquid, going out from a point. */
    void ripple(double x, double y, double strength) { int best = 0; double low = 1e9; for (int i = 0; i < RINGS; i++) { double v = ring[i] == null ? -1 : ring[i][2] * Math.exp(-(clock - ring[i][3]) * 1.4); if (v < low) { low = v; best = i; } } ring[best] = new double[]{x, y, strength, clock}; }

    void advance(double dt, double hour, double minute, double right, double top) {
        double gx = Math.sin(Math.toRadians(right)) * 820, gy = Math.sin(Math.toRadians(top)) * 820, force = Math.hypot(gx, gy), h0 = lastHour < 0 ? hour : lastHour, m0 = lastMinute < 0 ? minute : lastMinute; double[] turn = {turned(hour - h0) / Math.max(dt, .001), turned(minute - m0) / Math.max(dt, .001)}, now = {hour * TAU, minute * TAU}; lastHour = hour; lastMinute = minute;
        for (int i = 0; i < 2; i++) turn[i] = Math.min(Math.max(turn[i], -3), 3); clock += dt; spare = Math.min(spare + dt, .12);
        for (; spare >= DT; spare -= DT) {
            age += DT;
            for (int k = 0; k < 15; k++) { double q = 0; if (age > 2.4 || total[k] == 0) q = 1; else for (int b = 0; b < BEADS; b++) if (what[b] == k && age > there[b]) q += size[b] * size[b] / total[k]; double s = k < 2 ? 130 : 210; growing[k] += (s * (q - grown[k]) - 1.04 * Math.sqrt(s) * growing[k]) * DT; grown[k] += growing[k] * DT; }
            moving[0] += (gx * .10 - mid[0] * 150 - moving[0] * 9) * DT; moving[1] += (gy * .10 - mid[1] * 150 - moving[1] * 9) * DT; mid[0] += moving[0] * DT; mid[1] += moving[1] * DT;
            for (int m = 0; m < 3; m++) { double om = (9 + 5.5 * m) * (9 + 5.5 * m), th = Math.atan2(gx, gy + 1e-9), c = (m == 0 ? .5 : m == 1 ? .2 : .1) * Math.min(force / 190, 1); for (int j = 0; j < 2; j++) { double want = (j == 0 ? Math.cos((m + 2) * th) : Math.sin((m + 2) * th)) * c; swing[m][j] += ((want - mode[m][j]) * om - swing[m][j] * (3.2 + m)) * DT; mode[m][j] += swing[m][j] * DT; } }
            for (int i = 0; i < 2; i++) { double side = gx * Math.cos(now[i]) - gy * Math.sin(now[i]), want = side * (i == 1 ? .000135 : .00010) - turn[i] * (i == 1 ? .030 : .02); bending[i] += ((want - bend[i]) * 190 - bending[i] * 11) * DT; bend[i] += bending[i] * DT; }
        }
    }

    private static double turned(double v) { return (v - Math.rint(v)) * TAU; }

    /** Writes everything down for the shader. */
    void tell(double hour, double minute, double second) {
        blobCount = 0; double w = age;
        if (w < 2.4) for (int b = 0; b < BEADS; b++) {
            if (w >= there[b] + .16) continue; double u = part(b, w), q = size[b] * (1 - ease(there[b] - .02, there[b] + .15, w)); blob(b, u, q); if (u > 0 && u < 1) blob(b, part(b, w - .035), q * .62);
        }
        double s = second * TAU, on = ease(.55, 1.05, w); for (int i = 0; i < TAIL; i++) { double lag = TRAIL[i][0] * (1 + .05 * Math.sin(clock * (2.9 - .16 * i) + i * 1.3)), a = s - Math.toRadians(lag * (.4 + .6 * on)), q = TRAIL[i][1] * (i == 0 ? 1 : 1 + .10 * Math.sin(clock * 3.1 - i * .9)); put(trail, i, 193 * Math.sin(a), 193 * Math.cos(a), q * on, TRAIL[i][2]); } put(trail, 11, 0, 0, 0, 1);
        for (int i = 0; i < 2; i++) { double a = (i == 0 ? hour : minute) * TAU, g = Math.max(0, grown[i]), th = Math.min(1, .35 + .65 * g); put(hands, i, Math.cos(a), Math.sin(a), LENGTH[i] * g, bend[i]); put(forms, i, FORM[i][0] * th, FORM[i][1] * th, FORM[i][2], FORM[i][3]); }
        double gp = ease(.45, .95, w); double[] l = new double[3], th = new double[3]; for (int i = 0; i < 3; i++) { l[i] = Math.hypot(mode[i][0], mode[i][1]) * gp; th[i] = Math.atan2(mode[i][1], mode[i][0]); } put(pool, 0, gp > .01 ? 15 * gp : 0, l[0], th[0], 0); put(pool2, 0, l[1], th[1], l[2], th[2]); middle[0] = (float) mid[0]; middle[1] = (float) mid[1];
        for (int i = 0; i < 12; i++) marks[i] = i == 6 ? 0 : (float) Math.max(0, Math.min(1.12, grown[MARK + i])); day = (float) Math.min(1, Math.max(0, grown[DAY])); for (int i = 0; i < RINGS; i++) { double[] q = ring[i]; if (q == null || clock - q[3] > 3.6) put(rings, i, 0, 0, 0, -1); else put(rings, i, q[0], q[1], q[2], clock - q[3]); }
    }

    double time() { return clock; }

    private double part(int b, double w) { return Math.pow(Math.max(0, Math.min(1, (w - go[b]) / (there[b] - go[b]))), 2.1); }

    private void blob(int b, double u, double q) {
        if (blobCount >= BLOBS || q < .05) return; double x = at[b][0] * (1 - u) + to[b][0] * u, y = at[b][1] * (1 - u) + to[b][1] * u, t = spin[b] * Math.sin(Math.PI * Math.pow(u, .8)) * .55, c = Math.cos(t), s = Math.sin(t); put(blobs, blobCount++, x * c + y * s, y * c - x * s, q, 0);
    }

    private static void put(float[] f, int i, double a, double b, double c, double d) { f[4 * i] = (float) a; f[4 * i + 1] = (float) b; f[4 * i + 2] = (float) c; f[4 * i + 3] = (float) d; }
}
