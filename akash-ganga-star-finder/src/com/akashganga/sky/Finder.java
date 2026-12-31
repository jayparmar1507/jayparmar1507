package com.akashganga.sky;

import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;

/** Decides what the watch is pointing at, when it steps forward, and how to guide the wrist to something else. */
final class Finder {
    interface Touch { void tick(boolean strong); }

    static final double SETTLE = .65, FORWARD = 1.35, BACK = .85;
    private final Catalog sky; private final Touch touch;
    /** What stands forward now, what the ring is closing on, and what the arrow leads to. */
    Thing focus, near, guide;
    /** 0 far away in the sky, 1 fully forward. */
    double forward, settled, ring = 0, sinceLock, guideTime, arrow, arrowShow, open = 1;
    /** Set by the stage: whether to look for anything, how long the aim must rest, and whether the watch itself is showing. */
    boolean search = true, home, blind; double settle = SETTLE, dialTurn;
    /** 1 when the found object grows out of its true place in the sky, 0 when it grows out of the middle of the dial. */
    double anchor = 1;
    /** 1 while the picture stands the way the dial's galaxy does, 0 when it is the true sky. */
    double glide; private boolean homing; /** Seconds in which something sinks back into the dial. */ double homeTime = 1.7;
    boolean leaving; private double away, u;
    /** Backdrop: middle and turn in galactic degrees, and how the watch was held when the object was found. */
    double[] back = {0, 0, 0}, held; private double[] last; private double speed;
    private static final double[][] VIEWS = {{355, -9}, {74, -3}, {289, -1}, {3, -2}, {28, -3}, {332, -1}, {110, -1}};

    private static final double[][] FROM_DIAL = {{355, -9}, {332, -1}, {28, -3}, {3, -2}, {305, -1}, {52, -3}};

    Finder(Catalog sky, Touch touch) { this.sky = sky; this.touch = touch; }

    static double ease(double t) { return t * t * (3 - 2 * t); }

    static double reach(Thing t) { return t.kind == Thing.STAR ? Astro.clamp(8.6 - .95 * Math.max(0, t.magnitude - .3), 5, 8.6) : t.kind == Thing.GALAXY ? 7.5 : t.kind == Thing.PLANET && t.planet > 5 ? 4.5 : 9; }

    static double apart(double[] a, double[] b) { return Math.acos(Astro.clamp(Astro.dot(a, b), -1, 1)) / Astro.RAD; }

    /** One step. "view" holds the rows right, up, forward of the watch in the world; "hand" is how the arrow must be read: -1 when the watch is looked down on. */
    void step(double dt, double[] view, double hand, double[] worldToGalaxy) {
        double[] f = {view[6], view[7], view[8]}, q = Astro.rotation(view);
        double turn = last == null ? 0 : Astro.between(last, q) / Math.max(dt, 1e-3); last = q; speed += (turn - speed) * Math.min(1, dt * 8); double goal = homing || (focus != null && anchor == 0 && !leaving && forward < .999) ? 1 : 1 - open; if (home || forward >= .999) glide = goal; else if (glide != goal) glide = goal > glide ? Math.min(goal, glide + dt / .7) : Math.max(goal, glide - dt / .7);
        if (focus != null) {
            sinceLock += dt; double d = blind ? 0 : apart(f, focus.now); boolean gone = !blind && d > reach(focus) + 6.5 || !blind && focus.now[2] < -.09; away = gone ? away + dt : 0;
            if (away > .28 || (gone && speed > 90)) leaving = true;
            if (leaving && !gone && d < reach(focus) && speed < 30 && guide == null && search) leaving = false;
            u = Astro.clamp(u + (leaving ? -dt / (homing ? homeTime : search ? BACK : .62) : dt / FORWARD), 0, 1); forward = ease(u);
            if (leaving && u <= 0) { focus = null; leaving = false; settled = 0; near = null; }
        }
        Thing best = null; double score = 1;
        if (blind) best = focus == null ? guide : null;       // no compass: what is asked for simply comes
        else if (focus == null && search) for (int i = 0; i < sky.things.size(); i++) {
            Thing t = sky.things.get(i); if (t.now[2] < .02 || (guide != null && t != guide)) continue;
            double d = apart(f, t.now) / reach(t), s = d + (t.kind == Thing.STAR ? .12 * Math.max(0, t.magnitude) : t.kind == Thing.GALAXY ? .06 : -.03) - (t == near ? .08 : 0); if (d < 1 && s < score) { score = s; best = t; }
        }
        if (focus == null) {
            if (best != near) { near = best; settled = 0; }
            if (near != null) { if (speed < 34) settled += dt / settle; else settled = Math.max(0, settled - dt * 1.5); if (settled >= 1) lock(near, view, worldToGalaxy); } else settled = 0;
        }
        ring += ((near != null && focus == null ? 1 : 0) - ring) * Math.min(1, dt * 7);
        if (guide != null) {
            guideTime += dt; double[] g = {Astro.dot(guide.now, new double[]{view[0], view[1], view[2]}), Astro.dot(guide.now, new double[]{view[3], view[4], view[5]})}; double want = Math.atan2(g[0] * hand, g[1]), d = Math.IEEEremainder(want - arrow, 2 * Math.PI);
            arrow = arrowShow < .02 ? want : arrow + d * Math.min(1, dt * 9); if (guideTime > 45 || guide.now[2] < .02) guide = null;
        }
        boolean point = guide != null && !blind && focus != guide && apart(f, guide.now) > (arrowShow > .5 ? 26 : 30); arrowShow += ((point ? 1 : 0) - arrowShow) * Math.min(1, dt * 6);
    }

    private void lock(Thing t, double[] view, double[] worldToGalaxy) {
        double[] seen = home ? shown(view, worldToGalaxy) : null; focus = t; forward = 0; u = 0; sinceLock = 0; away = 0; leaving = false; held = view.clone(); anchor = home ? 0 : 1; homing = false; if (t == guide) guide = null;
        // the galaxy view that needs the smallest turn from here, so the picture glides instead of spinning
        double[] now = Astro.rotation(seen != null ? seen : Astro.times(view, Astro.transposed(worldToGalaxy))); double least = 1e9;
        if (t.kind == Thing.GALAXY) { double[] v = turned(0, 0, now); back = new double[]{0, 0, v[0]}; }
        else if (home) { double[] w = FROM_DIAL[(sky.things.indexOf(t) & 0x7fffffff) % FROM_DIAL.length], v = turned(w[0], w[1], now); back = new double[]{w[0], w[1], v[0]}; }
        else for (double[] w : VIEWS) { double[] v = turned(w[0], w[1], now); if (v[1] < least) { least = v[1]; back = new double[]{w[0], w[1], v[0]}; } }
        if (touch != null && !home) touch.tick(true);
    }

    private static double[] turned(double l, double b, double[] now) {
        double best = 1e9, roll = 0; for (int r = 0; r < 360; r += 4) { double d = Astro.between(now, Astro.rotation(galaxy(l, b, r))); if (d < best) { best = d; roll = r; } }
        return new double[]{roll, best};
    }

    /** Rows right, up, forward of a view of the galaxy, in galactic coordinates. */
    static double[] galaxy(double l, double b, double roll) {
        double cl = Math.cos(l * Astro.RAD), sl = Math.sin(l * Astro.RAD), cb = Math.cos(b * Astro.RAD), sb = Math.sin(b * Astro.RAD), c = Math.cos(roll * Astro.RAD), s = Math.sin(roll * Astro.RAD);
        double[] f = {cb * cl, cb * sl, sb}, r = {sl, -cl, 0}, u = Astro.cross(r, f);
        return new double[]{r[0] * c - u[0] * s, r[1] * c - u[1] * s, r[2] * c - u[2] * s, u[0] * c + r[0] * s, u[1] * c + r[1] * s, u[2] * c + r[2] * s, f[0], f[1], f[2]};
    }

    /** The sky as shown: the true direction, or the galaxy of the dial, gliding to the backdrop as something comes forward. Rows in galactic coordinates. */
    double[] shown(double[] view, double[] worldToGalaxy) {
        double[] now = Astro.times(view, Astro.transposed(worldToGalaxy)); double w = focus == null ? 0 : forward, o = ease(glide);
        if (o > 0) now = Astro.view(Astro.mix(Astro.rotation(now), Astro.rotation(galaxy(3, -2.5, 60 - dialTurn)), o));
        if (w > 0) {
            double[] d = Astro.times(view, Astro.transposed(held)), k = Astro.mix(new double[]{1, 0, 0, 0}, Astro.rotation(new double[]{d[0], d[1], d[2]}, new double[]{d[3], d[4], d[5]}, new double[]{d[6], d[7], d[8]}), .22), m = Astro.view(k); m[6] = -m[6]; m[7] = -m[7]; m[8] = -m[8];
            double slow = focus.kind == Thing.GALAXY ? .12 : .42; now = Astro.view(Astro.mix(Astro.rotation(now), Astro.rotation(Astro.times(m, galaxy(back[0] - slow * sinceLock, back[1] + .6 * Math.sin(sinceLock * .43), back[2] + slow * .8 * sinceLock))), w));
        }
        return now;
    }

    /** Lets go of everything: the watch is showing afresh. */
    void clear() { focus = near = guide = null; forward = settled = ring = arrowShow = u = 0; leaving = homing = false; anchor = 1; }

    /** Sends what has come forward back into the distance, towards the middle of the dial. */
    void release() { guide = near = null; settled = 0; anchor = 0; search = false; if (focus != null) { leaving = homing = true; glide = 1; } }

    boolean restless() { return speed > 8; }

    /** Tap or turn of the bezel: lead the wrist to the next beautiful thing that is up now. */
    void next(int step) {
        List<Thing> up = tour(); if (up.isEmpty()) return;
        Thing at = guide != null ? guide : focus; int i = at == null ? -1 : up.indexOf(at); if (i < 0 && step < 0) i = 0;
        Thing t = up.get(((i + step) % up.size() + up.size()) % up.size()); if (t == focus && !leaving) { guide = null; return; }
        guide = t; guideTime = 0; if (focus != null) leaving = true; near = null; settled = 0; if (touch != null) touch.tick(false);
    }

    /** The Moon, the planets the eye can see, the heart of the galaxy, then the brightest stars, all well above the horizon. */
    List<Thing> tour() {
        List<Thing> a = new ArrayList<Thing>();
        for (Thing t : sky.things) if (t.altitude() > 12 && t.kind != Thing.SUN && !(t.planet > 5) && (t.kind != Thing.STAR || t.magnitude < 1.7)) a.add(t);
        Collections.sort(a, new Comparator<Thing>() { @Override public int compare(Thing x, Thing y) { return Double.compare(order(x), order(y)); } });
        return a;
    }

    private static double order(Thing t) { return t.kind == Thing.MOON ? -100 : t.kind == Thing.PLANET ? -50 + t.magnitude : t.kind == Thing.GALAXY ? -20 : t.magnitude; }

    private static final String[] WINDS = {"North", "North-east", "East", "South-east", "South", "South-west", "West", "North-west"};

    static String wind(double[] v) { double a = Math.atan2(v[0], v[1]) / Astro.RAD; return WINDS[((int) Math.round(a / 45) % 8 + 8) % 8]; }

    static String where(double[] v) { long a = Math.round(Math.asin(Astro.clamp(v[2], -1, 1)) / Astro.RAD); return a > 78 ? "Straight overhead" : a < 0 ? wind(v) + "  ·  at the horizon" : wind(v) + "  ·  " + a + "° up"; }
}
