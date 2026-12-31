package com.para.silver;

import java.nio.ByteBuffer;
import java.util.Random;

/** Some nine hundred particles of a heavy liquid in a shallow black dish (after Clavet, Beaudoin and Poulin 2005). Units: the screen is 450 wide, x to the right, y up, the middle is nought. */
final class Liquid {
    /** Distance between particles, how far they feel each other inside a drop, and across to another drop. */
    static final double S = 3.6, HR = 2.2 * S, FAR = 1.45 * HR, HALF = 160, WALL = 147, DT = 1 / 150.;
    static final int BEAT = 5;                                    // steps in a thirtieth of a second, the beat for decisions
    private static final double SHARE = 10.35, REST = 2.75; static double STIFF = 12000, STIFFER = 26000, SMOOTH = 12;
    private static final int IDS = 60, MANY = 26, NC = (int) (2 * HALF / FAR) + 3;
    /** Where a drop likes to rest: distance from the middle, angle, size. */
    private static final double[][] CUPS = {{94, 22, 9}, {122, 41, 5.5}, {98, 93, 7.5}, {112, 119, 8.5}, {130, 84, 5}, {94, 155, 9.5}, {92, 199, 5.5}, {121, 171, 5.2}, {106, 226, 10}, {131, 248, 5.5}, {97, 259, 6.5}, {116, 284, 9}, {103, 334, 8}, {88, 349, 4.8}, {134, 143, 4.2}, {128, 4, 4.4}};
    /** The same as x, y, size, the largest first. */
    static final double[][] CUP = new double[CUPS.length][];
    static { for (int i = 0; i < CUPS.length; i++) { double a = Math.toRadians(CUPS[i][1]); CUP[i] = new double[]{CUPS[i][0] * Math.sin(a), CUPS[i][0] * Math.cos(a), CUPS[i][2]}; } java.util.Arrays.sort(CUP, (p, q) -> Double.compare(q[2], p[2])); }

    final int n; final double[] x, y, vx, vy; private final double[] px, py, rho, hard, mx, my, startX, startY, calmX, calmY; final int[] clan; private final int[] startClan, calmClan;
    private final int[] head = new int[NC * NC + 1], cellOf, order, sc, one, two; private final float[] sx, sy, wayX, wayY, wayD, wayQ; private int pairs; private final float[] rough = new float[41 * 41]; private final Random dice = new Random(11);
    private final double[] homeX = new double[IDS], homeY = new double[IDS], homeZ = new double[IDS], mob = new double[IDS], meet = new double[IDS], fresh = new double[IDS], round = new double[IDS], firm = new double[IDS];
    /** Seconds since the watch woke; how much the dish is being tipped about, from 0 to 1. */
    double age; double wild; private double peace; static double CALM = 2.5, ROUND = 14, LEAST = .4, OWN = 70; boolean apart; private int step, beats, split = -1, settle = -1, quiet, still; private double sep = 1, atX, atY; private boolean asleep;

    /** Reads how the drops lie before the watch wakes, and how when all is calm. */
    Liquid(ByteBuffer b) {
        n = b.getInt(); x = new double[n]; y = new double[n]; vx = new double[n]; vy = new double[n]; px = new double[n]; py = new double[n]; rho = new double[n]; startX = new double[n]; startY = new double[n]; calmX = new double[n]; calmY = new double[n]; calmClan = new int[n]; clan = new int[n]; startClan = new int[n]; hard = new double[n]; mx = new double[n]; my = new double[n]; cellOf = new int[n]; order = new int[n]; sc = new int[n]; sx = new float[n]; sy = new float[n]; one = new int[n * MANY]; two = new int[n * MANY]; wayX = new float[n * MANY]; wayY = new float[n * MANY]; wayD = new float[n * MANY]; wayQ = new float[n * MANY]; sumX = new double[n]; sumY = new double[n]; sumW = new double[n];
        for (int i = 0; i < n; i++) { startX[i] = b.getFloat(); startY[i] = b.getFloat(); startClan[i] = b.get(); } if (b.hasRemaining()) for (int i = 0; i < n; i++) { calmX[i] = b.getFloat(); calmY[i] = b.getFloat(); calmClan[i] = b.get(); } ground(); wake();
    }

    static double ease(double a, double b, double v) { double t = Math.min(Math.max((v - a) / (b - a), 0), 1); return t * t * (3 - 2 * t); }

    /** The glass is a little rougher in some places than in others, so drops do not all move alike. */
    private void ground() {
        Random r = new Random(5); float[] a = new float[41 * 41]; for (int i = 0; i < a.length; i++) a[i] = (float) r.nextGaussian();
        for (int i = 0; i < 41; i++) for (int j = 0; j < 41; j++) { float s = 0, w = 0; for (int p = -3; p <= 3; p++) for (int q = -3; q <= 3; q++) { int c = i + p, d = j + q; if (c < 0 || d < 0 || c > 40 || d > 40) continue; float k = (float) Math.exp(-(p * p + q * q) / 2.5); s += k * a[c * 41 + d]; w += k; } rough[i * 41 + j] = s / w; }
        float[] o = rough.clone(); java.util.Arrays.sort(o); float lo = o[(int) (o.length * .55)], hi = o[(int) (o.length * .97)]; for (int i = 0; i < rough.length; i++) rough[i] = Math.min(Math.max((rough[i] - lo) / (hi - lo), 0), 1) * 3.2f;
    }

    /** Back to many scattered drops. */
    void wake() {
        System.arraycopy(startX, 0, x, 0, n); System.arraycopy(startY, 0, y, 0, n); System.arraycopy(startClan, 0, clan, 0, n); java.util.Arrays.fill(vx, 0); java.util.Arrays.fill(vy, 0);
        for (int i = 0; i < IDS; i++) { homeZ[i] = 0; mob[i] = 1; meet[i] = 0; fresh[i] = 1; round[i] = 1; firm[i] = .5; } age = 0; wild = peace = 0; apart = false; step = beats = quiet = still = 0; split = settle = -1; sep = 1; asleep = false;
    }

    /** Straight to how it looks when it has come to rest. */
    void rest() { wake(); System.arraycopy(calmX, 0, x, 0, n); System.arraycopy(calmY, 0, y, 0, n); System.arraycopy(calmClan, 0, clan, 0, n); age = 10; settle = 0; beats = 100; peace = 1; for (int i = 0; i < 5; i++) advance(0, 0); }

    /** Every drop is at rest, and nothing has to be worked out until something moves. */
    boolean asleep() { return asleep; }

    void stir() { asleep = false; still = 0; }

    /** Moves everything on by one step. The lean is in degrees: right side down, top side down. */
    void advance(double right, double top) {
        if (asleep) { if (Math.hypot(right - atX, top - atY) > 1.5) stir(); else { age += DT; return; } }
        double w = age, pull = ease(.12, .55, w) * (1 - ease(1.15, 2.1, w)), g = 1500 * ease(.9, 1.9, w) * (.42 + .36 * wild);
        move(g * Math.sin(Math.toRadians(right)), g * Math.sin(Math.toRadians(top)), 6.4 * ease(.12, .4, w), 46 * pull, 22 * pull * (1 - ease(.5, 1.1, w)), .62 + 1.3 * pull + CALM * peace, (1 - pull) * (w > .3 ? 330 : 900), 980 - 480 * wild);
        age += DT; wild += ((apart ? 1 : 0) - wild) * (1 - Math.exp(-DT / (apart ? .22 : .45))); if (++step % BEAT == 0) beat(Math.hypot(right, top), right, top);
    }

    // ---- decisions, thirty times a second ----

    private void beat(double lean, double right, double top) {
        beats++; boolean calm = !apart && age > 2.6 && lean < 4 && (settle < 0 || beats - settle > 70); peace += ((calm ? 1 : 0) - peace) * (calm ? .03 : .3); if (settle < 0 && !apart && age > 2.4 && lean < 4) settle = beats - 2; for (int i = 0; i < IDS; i++) fresh[i] += (1 - fresh[i]) * .10; roundness();
        if (split >= 0) sep = ease(0, 18, beats - split); else sep = 1;
        if (!apart) { quiet = 0; if (age > 2.2 && lean > 7.5 && (settle < 0 || beats - settle > 30)) divide(); }
        else { quiet = lean < 5 ? quiet + 1 : 0; if (beats - split > 40 && quiet > 24) calm(); }
        int s = settle < 0 ? -1 : beats - settle; if (!apart && s >= 4 && s < 48 && (s - 4) % 6 == 0) toss();
        if (beats % 6 == 1 && age > .95) part();
        if (beats % 3 == 0 && age > .7 && (split < 0 || beats - split > 26)) join(s >= 0 && s < 68);
        if (!apart && age > 1) pool();
        double most = 0; for (int i = 0; i < n; i++) most = Math.max(most, vx[i] * vx[i] + vy[i] * vy[i]);
        still = !apart && age > 3 && s != 0 && (s < 0 || s > 60) && most < 144 ? still + 1 : 0; if (still > 20) { asleep = true; atX = right; atY = top; java.util.Arrays.fill(vx, 0); java.util.Arrays.fill(vy, 0); }
    }

    /** The largest drop is always the pool. */
    private void pool() {
        int[] many = new int[IDS]; int c = 0; for (int i = 0; i < n; i++) many[clan[i]]++; for (int q = 1; q < IDS; q++) if (many[q] > many[c]) c = q; if (c == 0) return;
        for (int i = 0; i < n; i++) clan[i] = clan[i] == c ? 0 : clan[i] == 0 ? c : clan[i]; for (int q : new int[]{0, c}) { homeZ[q] = 0; meet[q] = 0; mob[q] = 1; fresh[q] = 1; round[q] = 0; }
    }

    /** Shaken: the pool comes apart into drops that touch but do not join. */
    void divide() {
        int[] now = new int[IDS]; int last = 0; for (int i = 0; i < n; i++) { int c = clan[i]; if (c > 0) { if (now[c] == 0) now[c] = ++last; clan[i] = now[c]; } }      // fresh numbers for the drops that are there
        double cx = 0, cy = 0; int k = 0; for (int i = 0; i < n; i++) if (clan[i] == 0) { cx += x[i]; cy += y[i]; k++; } if (k < 60 || last > 48) return; cx /= k; cy /= k;
        double[] a = {.7, 2.5, 4.1, 5.4, .1, 3.3}, q = {12, 30, 34, 30, 40, 42}, w = {14, 5, 1, 3, -7, -8}; double turn = dice.nextDouble() * 6.2832;
        for (int i = 0; i < n; i++) {
            if (clan[i] > 0 && Math.hypot(x[i] - cx, y[i] - cy) >= 52) continue;
            int best = 0; double low = 1e9; for (int j = 0; j < 6; j++) { double d = Math.hypot(x[i] - cx - q[j] * Math.cos(a[j] + turn), y[i] - cy - q[j] * Math.sin(a[j] + turn)) - w[j]; if (d < low) { low = d; best = j; } } clan[i] = 50 + best;
        }
        for (int i = 0; i < IDS; i++) { mob[i] = i == 0 ? 1 : i == 50 ? .95 : .55 + .7 * dice.nextDouble(); meet[i] = 0; homeZ[i] = 0; fresh[i] = 1; } split = beats; settle = -1; apart = true; sep = 0; quiet = 0; stir();
    }

    /** Calm again: some drops go home to their cups, the rest join the pool. */
    private void calm() {
        apart = false; settle = beats; int[] k = new int[IDS]; double[] cx = new double[IDS], cy = new double[IDS]; sums(k, cx, cy); boolean[] left = new boolean[IDS], stay = new boolean[IDS];
        for (int c = 1; c < IDS; c++) left[c] = k[c] > 0 && size(k[c]) < 12;
        for (int j = 0; j < 13; j++) {
            double[] u = CUP[j]; int best = -1; double low = 1e9; for (int c = 1; c < IDS; c++) if (left[c]) { double d = Math.hypot(cx[c] - u[0], cy[c] - u[1]), v = Math.abs(size(k[c]) - u[2]) * 9 + d * .35; if (d < 75 && v < low) { low = v; best = c; } }
            if (best > 0 && Math.abs(size(k[best]) - u[2]) < 3.2) { left[best] = false; stay[best] = true; home(best, u, 520); }
        }
        for (int i = 0; i < n; i++) if (!stay[clan[i]]) clan[i] = 0; for (int i = 0; i < IDS; i++) { meet[i] = 0; mob[i] = 1; }
    }

    private static double size(int k) { return Math.sqrt(k * SHARE / Math.PI); }

    private void home(int c, double[] u, double z) { homeX[c] = u[0]; homeY[c] = u[1]; homeZ[c] = z; }

    private void sums(int[] k, double[] cx, double[] cy) { for (int i = 0; i < n; i++) { int c = clan[i]; k[c]++; cx[c] += x[i]; cy[c] += y[i]; } for (int c = 0; c < IDS; c++) if (k[c] > 0) { cx[c] /= k[c]; cy[c] /= k[c]; } }

    /** The pool throws a round drop towards an empty cup. */
    private void toss() {
        double[] to = null; double low = 1e9; for (double[] u : CUP) {
            if (u[2] <= 4.3) continue; double any = 1e9, pool = 1e9; boolean going = false; for (int i = 0; i < n; i++) { double d = Math.hypot(x[i] - u[0], y[i] - u[1]); any = Math.min(any, d); if (clan[i] == 0) pool = Math.min(pool, d); }
            for (int c = 1; c < IDS; c++) going |= homeZ[c] > 0 && Math.abs(homeX[c] - u[0]) + Math.abs(homeY[c] - u[1]) < 1; if (any > u[2] + 5 && pool > 14 && pool < 105 && !going && pool - 5 * u[2] < low) { low = pool - 5 * u[2]; to = u; }
        }
        if (to == null) return; int[] used = new int[IDS]; for (int i = 0; i < n; i++) used[clan[i]]++; int c = 1; while (c < IDS && used[c] > 0) c++; if (c == IDS) return;
        double[] e = middle(nearest(to[0], to[1], 4)); double l = Math.hypot(to[0] - e[0], to[1] - e[1]) + 1e-6, ux = (to[0] - e[0]) / l, uy = (to[1] - e[1]) / l; int[] m = nearest(e[0] - ux * to[2] * .75, e[1] - uy * to[2] * .75, Math.max(3, (int) Math.round(Math.PI * to[2] * to[2] / SHARE))); double wx = 0, wy = 0;
        for (int i : m) { wx += vx[i] / m.length; wy += vy[i] / m.length; } for (int i : m) { clan[i] = c; vx[i] = wx + ux * 46; vy[i] = wy + uy * 46; } home(c, to, 430); meet[c] = -8; fresh[c] = 0; round[c] = 0; mob[c] = 1;
    }

    private double[] middle(int[] m) { double a = 0, b = 0; for (int i : m) { a += x[i] / m.length; b += y[i] / m.length; } return new double[]{a, b}; }

    /** Those of the pool that lie nearest to a point. */
    private int[] nearest(double a, double b, int k) {
        int[] m = new int[k]; double[] d = new double[k]; java.util.Arrays.fill(d, 1e18); for (int i = 0; i < n; i++) { if (clan[i] != 0) continue; double q = (x[i] - a) * (x[i] - a) + (y[i] - b) * (y[i] - b); int j = k - 1; if (q >= d[j]) continue; while (j > 0 && d[j - 1] > q) { d[j] = d[j - 1]; m[j] = m[j - 1]; j--; } d[j] = q; m[j] = i; } return m;
    }

    /** Drops that rest against each other for a while join, one pair at a time. */
    private void join(boolean slowly) {
        int[] k = new int[IDS], touch = new int[IDS * IDS]; for (int i = 0; i < n; i++) k[clan[i]]++; for (int m = 0; m < pairs; m++) { int a = clan[one[m]], b = clan[two[m]]; if (a != b) { touch[a * IDS + b]++; touch[b * IDS + a]++; } } boolean done = false;
        for (int size = 1; size <= n; ) {
            int c = -1, next = n + 1; for (int q = 0; q < IDS; q++) if (k[q] >= size && k[q] < next) { next = k[q]; c = q; } if (c < 0) break;
            for (c = 0; c < IDS; c++) if (k[c] == next) {
                int best = 0; for (int q = 0; q < IDS; q++) if (touch[c * IDS + q] > touch[c * IDS + best]) best = q; meet[c] = touch[c * IDS + best] >= Math.min(4, 1 + k[c] / 3) ? meet[c] + 1 : Math.max(0, meet[c] - 1); double need = homeZ[c] > 0 ? slowly ? 9 : 4 : 3 + 7 * (c * 37 % 11) / 11.;
                if (meet[c] > need && !done && k[c] <= k[best]) { for (int i = 0; i < n; i++) if (clan[i] == c) clan[i] = best; homeZ[c] = 0; meet[c] = 0; done = true; }
            }
            size = next + 1;
        }
    }

    /** A finger on the glass: the liquid springs away from it. */
    void touch(double a, double b) { stir(); for (int i = 0; i < n; i++) { double dx = x[i] - a, dy = y[i] - b, d = Math.hypot(dx, dy) + 1e-6, q = 150 * Math.exp(-d * d / 1400); vx[i] += dx / d * q; vy[i] += dy / d * q; } }

    // ---- movement ----

    /** Finds every pair of neighbours once, and how near they are. */
    private void look() {
        java.util.Arrays.fill(head, 0); for (int i = 0; i < n; i++) head[cellOf[i] = cell(y[i]) * NC + cell(x[i])]++; for (int c = 0, at = 0; c < head.length; c++) { int k = head[c]; head[c] = at; at += k; } for (int i = 0; i < n; i++) { int c = cellOf[i], k = head[c]++; order[k] = i; sx[k] = (float) x[i]; sy[k] = (float) y[i]; sc[k] = clan[i]; }
        int m = 0; final float near = (float) (HR * HR), far = (float) (FAR * FAR);      // head[c] is now where the next cell begins
        for (int a = 0; a < n; a++) {
            final float u = sx[a], v = sy[a]; final int c = sc[a], i = order[a], cell = cellOf[i]; int b = a + 1, end = Math.min(head[cell + 1], n);
            for (int part = 0; part < 2; part++) { for (; b < end; b++) { float dx = sx[b] - u, dy = sy[b] - v, d = dx * dx + dy * dy; if (d < far && (d < near || sc[b] != c) && m < one.length) { one[m] = i; two[m] = order[b]; wayX[m] = dx; wayY[m] = dy; wayD[m++] = d; } } b = head[cell + NC - 2]; end = head[cell + NC + 1]; }
        }
        pairs = m;
    }

    private static int cell(double v) { return Math.min(Math.max((int) ((v + HALF) / FAR) + 1, 1), NC - 2); }

    private void move(double gx, double gy, double middle, double pull, double swirl, double drag, double stick, double hold) {
        final double dt = DT; gather();
        for (int i = 0; i < n; i++) {
            int c = clan[i]; boolean shy = startClan[i] > 0; double a = x[i], b = y[i], r2 = a * a + b * b, f = (c > 0 ? middle : middle + ROUND * peace) / Math.sqrt(1 + r2 * (1 / 1764.)) + (shy ? 0 : pull), sw = shy ? 0 : swirl, ax = gx - f * a - sw * b, ay = gy - f * b + sw * a, lone = Math.min(Math.max(1 - rho[i] / (REST * .80), 0), 1), speed = vx[i] * vx[i] + vy[i] * vy[i];
            if (r2 > WALL * WALL) { double r = Math.sqrt(r2), k = (r - WALL) * 900 / r; ax -= a * k; ay -= b * k; }
            if (c > 0) for (double[] u : CUP) { double dx = u[0] - a, dy = u[1] - b, q = dx * dx + dy * dy, R = u[2] + 7.5; if (q < R * R) { q = Math.sqrt(q) + 1e-9; double z = hold * Math.sin(Math.PI * q / R) / q; ax += dx * z; ay += dy * z; } }
            if (c > 0) { double dx = cx[c] - a, dy = cy[c] - b, z = OWN / (1 + Math.sqrt(dx * dx + dy * dy) * .125); ax += dx * z; ay += dy * z; }
            ax *= mob[c]; ay *= mob[c]; boolean homing = homeZ[c] > 0; if (homing) { double dx = homeX[c] - a, dy = homeY[c] - b, q = Math.sqrt(dx * dx + dy * dy) + 1e-9, z = homeZ[c] / (q + 14); ax = ax * .25 + dx * z; ay = ay * .25 + dy * z; }
            double s = homing ? 0 : stick * lone * (1 - .9 * peace); if (s > 0) { double l = Math.sqrt(ax * ax + ay * ay) + 1e-9; if (speed < 49 && l < s) { vx[i] *= .77; vy[i] *= .77; ax = ay = 0; } else { double q = Math.max(l - s * .55, 0) / l; ax *= q; ay *= q; } }
            double d0 = c > 0 ? drag + 12 * peace : drag, rg = rough[Math.min(Math.max((int) ((b + HALF) / 8 + .5), 0), 40) * 41 + Math.min(Math.max((int) ((a + HALF) / 8 + .5), 0), 40)], d = 1 / (1 + dt * (d0 * (.4 + 1.6 * rg) + 3 * lone)); vx[i] = (vx[i] + ax * dt) * d; vy[i] = (vy[i] + ay * dt) * d;
        }
        final double thick = SMOOTH * (1 + 2 * peace) * dt * .5; for (int m = 0; m < pairs; m++) { float q = wayQ[m]; if (q <= 0) continue; int i = one[m], j = two[m]; double w = thick * q, ux = (vx[i] - vx[j]) * w, uy = (vy[i] - vy[j]) * w; vx[i] -= ux; vy[i] -= uy; vx[j] += ux; vy[j] += uy; }
        for (int i = 0; i < n; i++) { px[i] = x[i]; py[i] = y[i]; x[i] += vx[i] * dt; y[i] += vy[i] * dt; rho[i] = 0; hard[i] = 0; } look();
        final float hr = (float) (1 / HR); for (int m = 0; m < pairs; m++) { int i = one[m], j = two[m]; float l = (float) Math.sqrt(wayD[m]) + 1e-6f; wayD[m] = l; if (clan[i] != clan[j]) { wayQ[m] = 0; continue; } float q = 1 - l * hr, k = q * q; wayQ[m] = q; rho[i] += k; rho[j] += k; k *= q; hard[i] += k; hard[j] += k; }
        for (int i = 0; i < n; i++) { rho[i] -= REST; mx[i] = 0; my[i] = 0; } final double soft = dt * dt * .5 * STIFF, stiff = dt * dt * .5 * STIFFER, other = stiff * 4.8 * sep;
        for (int m = 0; m < pairs; m++) {
            int i = one[m], j = two[m]; double q = wayQ[m], l = wayD[m], D; if (q > 0) D = (soft * (rho[i] + rho[j]) + stiff * (hard[i] + hard[j]) * q) * q * firm[clan[i]]; else if (clan[i] != clan[j]) D = other * Math.min(fresh[clan[i]], fresh[clan[j]]) * (1 - l / FAR); else continue;
            D = Math.min(Math.max(D, -.5), .5) / l; double a = wayX[m] * D, b = wayY[m] * D; mx[i] -= a; my[i] -= b; mx[j] += a; my[j] += b;
        }
        for (int i = 0; i < n; i++) { rho[i] += REST; x[i] += mx[i]; y[i] += my[i]; double out = x[i] * x[i] + y[i] * y[i]; if (out > 153 * 153) { out = 153 / Math.sqrt(out); x[i] *= out; y[i] *= out; } double a = (x[i] - px[i]) / dt, b = (y[i] - py[i]) / dt, s = a * a + b * b; if (s > 620 * 620) { s = 620 / Math.sqrt(s); a *= s; b *= s; } vx[i] = a; vy[i] = b; }
    }

    // ---- what is drawn ----

    private final double[] cx = new double[IDS], cy = new double[IDS], sumX, sumY, sumW; private final int[] k = new int[IDS];

    private void gather() { java.util.Arrays.fill(k, 0); java.util.Arrays.fill(cx, 0); java.util.Arrays.fill(cy, 0); sums(k, cx, cy); }

    /** Pieces that have lost touch with the rest of their drop are drops of their own from now on. */
    private void part() {
        int[] up = new int[n], many = new int[n], used = new int[IDS], best = new int[IDS]; for (int i = 0; i < n; i++) up[i] = i; for (int m = 0; m < pairs; m++) if (clan[one[m]] == clan[two[m]]) { int a = root(up, one[m]), b = root(up, two[m]); if (a != b) up[a] = b; }
        java.util.Arrays.fill(best, -1); for (int i = 0; i < n; i++) many[root(up, i)]++; for (int i = 0; i < n; i++) { int c = clan[i]; used[c]++; if (up[i] == i && (best[c] < 0 || many[i] > many[best[c]])) best[c] = i; }
        int[] now = new int[n]; for (int i = 0; i < n; i++) if (up[i] == i && best[clan[i]] != i) { int c = 1; while (c < IDS && used[c] > 0) c++; if (c == IDS) break; used[c] = 1; now[i] = c; mob[c] = 1; homeZ[c] = 0; meet[c] = 0; fresh[c] = 1; round[c] = 0; firm[c] = LEAST; } for (int i = 0; i < n; i++) { int c = now[root(up, i)]; if (c > 0) clan[i] = c; }
    }

    private static int root(int[] up, int i) { while (up[i] != i) i = up[i] = up[up[i]]; return i; }

    /** A small drop pulls itself round. */
    private void roundness() {
        gather(); double[] s = new double[IDS]; for (int i = 0; i < n; i++) { int c = clan[i]; s[c] += (x[i] - cx[c]) * (x[i] - cx[c]) + (y[i] - cy[c]) * (y[i] - cy[c]); }
        for (int c = 0; c < IDS; c++) firm[c] = Math.min(Math.max(LEAST + (1 - LEAST) * (k[c] - 25) / 70., LEAST), 1);      // little drops need less strength, and with less they lie still
        for (int c = 1; c < IDS; c++) if (k[c] == 0 || k[c] > 13) round[c] = 0; else round[c] += ((Math.sqrt(s[c] / k[c]) / (S * .62 * Math.sqrt(k[c])) < 1.45 ? 1 : 0) - round[c]) * .10;
    }

    /** Places and speeds for the skin, drawn a little together so that it is smooth: x, y, speed x, speed y. */
    void surface(ByteBuffer o) {
        gather(); System.arraycopy(x, 0, mx, 0, n); System.arraycopy(y, 0, my, 0, n);
        for (int turn = 0; turn < 2; turn++) {
            for (int i = 0; i < n; i++) { sumX[i] = mx[i]; sumY[i] = my[i]; sumW[i] = 1; } for (int m = 0; m < pairs; m++) { int i = one[m], j = two[m]; float q = 1 - wayD[m] * wayD[m] * (float) (1 / (HR * HR)); if (q <= 0) continue; q *= q; sumX[i] += q * mx[j]; sumY[i] += q * my[j]; sumW[i] += q; sumX[j] += q * mx[i]; sumY[j] += q * my[i]; sumW[j] += q; }
            for (int i = 0; i < n; i++) { mx[i] = mx[i] * .28 + .72 * sumX[i] / sumW[i]; my[i] = my[i] * .28 + .72 * sumY[i] / sumW[i]; }
        }
        for (int i = 0; i < n; i++) {
            double a = mx[i], b = my[i]; int c = clan[i]; if (c > 0 && k[c] <= 13) { double q = k[c] * 1.917, r = round[c] * (q <= 11 ? .90 : Math.max(.28, .90 - .62 * (q - 11) / 15)); a = a * (1 - r) + cx[c] * r; b = b * (1 - r) + cy[c] * r; }
            o.putFloat((float) a).putFloat((float) b).putFloat((float) vx[i]).putFloat((float) vy[i]);
        }
    }

    /** Scatters the liquid in drops of many sizes and lets them round themselves. Used once, when the app is built. */
    static ByteBuffer scatter() {
        Random r = new Random(5); java.util.List<double[]> c = new java.util.ArrayList<double[]>(); int total = 0, want = 856; for (double[] u : CUP) { int m = Math.max(2, (int) Math.round(Math.PI * u[2] * u[2] / SHARE)); c.add(new double[]{u[0], u[1], u[2], m}); total += m; } int shy = c.size();
        while (total < want) {
            double q = 138 * Math.sqrt(.004 + .996 * r.nextDouble()), a = r.nextDouble() * 2 * Math.PI; int m = total < want - 34 ? (int) Math.min(1 - 9 * Math.log(1 - r.nextDouble()), 34) : Math.min(3, want - total); double R = S * .55 * Math.sqrt(m), px = q * Math.sin(a), py = q * Math.cos(a); boolean ok = r.nextDouble() < .0003;
            if (!ok) { ok = true; for (int i = 0; i < c.size() && ok; i++) ok = Math.hypot(px - c.get(i)[0], py - c.get(i)[1]) > R + c.get(i)[2] + (i < shy ? 9 : 4.5); } if (ok) { c.add(new double[]{px, py, R, m}); total += m; }
        }
        ByteBuffer b = ByteBuffer.allocate(4 + 9 * total); b.putInt(total); for (int i = 0; i < c.size(); i++) for (int j = 0; j < c.get(i)[3]; j++) { double q = c.get(i)[2] * Math.sqrt(r.nextDouble()), a = r.nextDouble() * 2 * Math.PI; b.putFloat((float) (c.get(i)[0] + q * Math.cos(a))).putFloat((float) (c.get(i)[1] + q * Math.sin(a))).put((byte) (i < shy ? i + 1 : 0)); }
        b.flip(); Liquid l = new Liquid(b); for (int i = 0; i < 230; i++) l.move(0, 0, 0, 0, 0, 6, 900, 0); ByteBuffer o = ByteBuffer.allocate(4 + 18 * total); o.putInt(total); l.write(o); ByteBuffer half = o.duplicate(); half.flip(); l = new Liquid(half); for (int i = 0; i < 11 * 150; i++) l.advance(0, 0); l.write(o); o.flip(); return o;
    }

    private void write(ByteBuffer o) { for (int i = 0; i < n; i++) o.putFloat((float) x[i]).putFloat((float) y[i]).put((byte) clan[i]); }
}
