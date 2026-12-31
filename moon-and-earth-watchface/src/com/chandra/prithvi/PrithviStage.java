package com.chandra.prithvi;

import static android.opengl.GLES30.*;

/** The Earth over the mountains of the Moon: where everything stands at a moment, and one picture of it. */
final class PrithviStage implements Stage {
    /** The Earth on the dial, close by, and in the always-on picture; where it comes up from; where the hands begin. */
    private static final double SMALL = 56, LARGE = 146, REST = 47, BELOW = -146, GAP = 7;
    /** Seconds: how long the closer look lasts, and how long the Earth needs to rise. */
    private static final double STAY = 9, RISE = 1.75;
    private final PrithviKit kit; private int nothing, width, height, count; private double px = 1;
    private double age = 9, near, speed, since = 99, turned; private boolean close;

    PrithviStage(PrithviKit k) { kit = k; }

    @Override public void attach() { nothing = Gfx.nothing(); }

    @Override public void size(int w, int h) { if (w <= 0 || h <= 0) return; width = w; height = h; px = 450. / Math.min(w, h); }

    /** The Earth comes up behind the mountains. */
    @Override public void wake() { age = 0; near = speed = turned = 0; since = 99; close = false; }

    /** Fly closer; or, while close, back at once. */
    @Override public void touch(double x, double y) { if (Math.hypot(x - width * .5, y - height * .5) * px > 215) return; close = !close; if (close) since = 0; }

    @Override public boolean busy() { return age < RISE + .4 || close || near > .001; }

    private static double ease(double t) { t = Math.min(Math.max(t, 0), 1); return t * t * t * (t * (6 * t - 15) + 10); }

    private static double soft(double a, double b, double x) { double t = Math.min(Math.max((x - a) / (b - a), 0), 1); return t * t * (3 - 2 * t); }

    private static double mix(double a, double b, double t) { return a + (b - a) * t; }

    @Override public void draw(double dt, long utc, long local, double right, double top) {
        dt = Math.min(Math.max(dt, 0), .1); if (Double.isNaN(dt)) dt = 0;
        if (age < 9) age += dt; if (since < 99) since += dt; if (since > STAY) close = false;
        // a weight on a soft spring: starts at once, arrives without a bump, and can be turned round on its way
        for (int i = 0; i < 4; i++) { double h = dt / 4, w = 3.6; speed += ((close ? 1 : 0) - near) * w * w * h - 2 * w * speed * h; near += speed * h; } if (!close && near < .0005 && Math.abs(speed) < .002) near = speed = 0;
        View v = new View(utc, local); double n = Math.min(Math.max(near, 0), 1.02);
        // from close by the eye also moves a little way round the Earth: by day towards the evening, at night towards the day
        if (close) { double k = 1 - Math.exp(-dt * 1.2); turned += (46 * ease(since / STAY) - turned) * k; } double noon = PrithviSky.wrap(v.middle - v.sun[1]), way = Math.abs(noon) < 72 ? Math.signum(noon) : -Math.signum(noon); v.swing = turned * n * (way == 0 ? 1 : way); if (near == 0) turned = 0;
        double from = soft(0, .2, age), rise = ease((age - .16) / RISE); v.radius = SMALL * Math.pow(LARGE / SMALL, n);
        if (age < .2) { v.radius = REST; v.light = .19 * (1 - from); } else { v.up = mix(BELOW, 0, rise); v.light = 1; }
        // things far away follow the eye, the ground stays behind
        v.lean(right, top); v.near = n; v.reach = 30 + 330 * soft(.12, 1.25, age); v.sweep = 640 * ease((age - .02) / 1.5) - 230; v.stars = soft(.1, 1.2, age); v.seconds = soft(1.3, 2.1, age); v.grain = ++count % 7 * 5.588; if (age >= 9) v.reach = v.sweep = 9999; paint(v);
    }

    /** The always-on picture: a small dim Earth, thin hands, markers and the date, moved a little every minute to spare the screen. */
    @Override public void ambient(long utc, long local) {
        long m = Math.floorDiv(local, 60000L), late = Math.floorMod(local, 60000L); View v = new View(utc - late, local - late); v.radius = REST; v.light = .19; v.moveX = Math.rint(3 * Math.sin(m * 2.4)); v.moveY = Math.rint(3 * Math.cos(m * 2.4)); v.reach = -999; v.ground = 0; v.dim = 1.25; paint(v);
    }

    /** One complete picture, for the list of faces. */
    @Override public void still(long utc, long local, boolean dim) { if (dim) { ambient(utc, local); return; } View v = new View(utc, local); v.radius = SMALL; v.light = v.stars = v.seconds = 1; v.reach = v.sweep = 9999; paint(v); }

    /** Everything that makes up one picture. */
    private static final class View {
        final long utc, local; final double[] sun; final double middle; double swing, radius, up, light, near, reach, sweep, stars, seconds, grain, right, top, moveX, moveY, ground = 1, dim = 1;
        View(long utc, long local) { this.utc = utc; this.local = local; sun = PrithviSky.sun(utc); middle = PrithviSky.middle(utc, local); }
        void lean(double r, double t) { right = Math.abs(r) <= 30 ? r : 0; top = Math.abs(t) <= 30 ? t : 0; }
    }

    private void paint(View v) {
        glBindFramebuffer(GL_FRAMEBUFFER, 0); glViewport(0, 0, width, height); glDisable(GL_DEPTH_TEST); glDisable(GL_BLEND); glDisable(GL_SCISSOR_TEST); glColorMask(true, true, true, true); glClearColor(0, 0, 0, 1); glClear(GL_COLOR_BUFFER_BIT); glBindVertexArray(nothing);
        double[] globe = PrithviSky.globe(v.middle + v.swing, PrithviSky.NORTH, PrithviSky.LEAN), noon = PrithviSky.towards(v.sun), sun = PrithviSky.seen(globe, noon), low = PrithviSky.seen(PrithviSky.globe(v.middle, PrithviSky.NORTH, PrithviSky.LEAN), noon);
        double a = Hands.hour(v.local), b = Hands.minute(v.local), c = Hands.second(v.local), side = low[0] < 0 ? 1 : -1, left = soft(-.11, .11, -low[0]), behind = .40 * (1 - soft(.05, .60, Math.abs(low[0]))), n = v.near, r = v.radius, begin = Math.max(r, SMALL) + GAP, size = 1 + .35 * n; int d = Hands.day(v.local) - 1;
        double hour = mix(121, 178, n), minute = mix(171, 204.5, n), drift = Math.floorMod(v.utc, 2400000L) / 2400000. * 2 * Math.PI;
        Gfx.Program p = kit.face.use().set("uPx", px).set("uHalf", width * .5 + v.moveX, height * .5 + v.moveY).set("uGrain", v.grain).set("uDim", v.dim);
        four(p, "uEarth", -v.right * .20, v.up - v.top * .20, r, v.light); four(p, "uGroundAt", -v.right * .07, -80 - 100 * n + 80 * size - v.top * .07, size, v.ground); four(p, "uStarsAt", -v.right * .42, -v.top * .42, 1 + .22 * n, v.stars);
        four(p, "uTurn", Math.sin(a), Math.cos(a), Math.sin(b), Math.cos(b)); four(p, "uReach", begin, hour, minute, v.reach); four(p, "uSecond", Math.sin(c), Math.cos(c), v.seconds, c / (2 * Math.PI)); four(p, "uDay", d % 8, d / 8, .84, 1 - soft(.25, .7, n));
        three(p, "uSun", sun[0], sun[1], sun[2]); three(p, "uNoon", noon[0], noon[1], noon[2]); three(p, "uWeight", left * (1 - behind), behind, (1 - left) * (1 - behind)); three(p, "uSweep", side, v.sweep, 210); p.set("uClouds", PrithviSky.clouds(v.utc, v.local) + .012 * Math.sin(drift), 0).rows("uGlobe", globe).rows("uLamp", lamp(v.right, v.top));
        p.map("uLand", 0, kit.land).map("uMaps", 1, kit.maps).map("uGround", 2, kit.ground).map("uRoom", 3, kit.room).map("uDate", 4, kit.date); glDrawArrays(GL_TRIANGLES, 0, 3); glActiveTexture(GL_TEXTURE0);
    }

    private static void four(Gfx.Program p, String n, double a, double b, double c, double d) { p.many(n, 4, new float[]{(float) a, (float) b, (float) c, (float) d}); }

    private static void three(Gfx.Program p, String n, double a, double b, double c) { p.many(n, 3, new float[]{(float) a, (float) b, (float) c}); }

    /** The room turns against the watch when the wrist is tilted. */
    private static double[] lamp(double right, double top) { double ax = Math.toRadians(-top * 1.25), ay = Math.toRadians(right * 1.25), ca = Math.cos(ax), sa = Math.sin(ax), cb = Math.cos(ay), sb = Math.sin(ay); return new double[]{cb, sb * sa, sb * ca, 0, ca, -sa, -sb, cb * sa, cb * ca}; }
}
