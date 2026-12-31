package com.chandra.prithvi;

import static android.opengl.GLES30.*;

/** The Moon face: today's true light on the real ground, and a flight down to the craters. */
final class ChandraScene implements Stage {
    private static final double RAD = Math.PI / 180, FAR = 168, NEAR = 640, DOWN = 1.27, UP = 1.13, STAY = 6.5, SWEEP = 1.5; private static final float[] CLEAR = {0, 0, 0, 0};
    /** Where the picture of the Moon was looked at from: the point in its middle. */
    private static final double LAT = 5.806 * RAD, LON = 7.303 * RAD;
    /** Places worth a visit: north, east, how much. */
    private static final double[][] PLACES = {{19, -10.3, .10}, {9, -21, .06}, {-9.5, -3, .06}, {-42, -10, .06}, {-57, -14, .06}, {48, -8, .04}, {-17, -38, .05}, {23, -46, .05}, {-11, 27, .06}, {30, 28, .03}, {-9, 57, .04}, {-25, 57, .05}, {27, 53, .03}, {46, 42, .02}, {-6, -64, .04}, {-43, -50, .03}, {43, -40, .03}, {-30, 20, .04}, {4, 8, .02}, {8, 40, .01}};
    private final ChandraKit kit; private Gfx.Sheet moon; private int nothing, width, height, count, last = -1; private double px, age, clock, flight, stay, drift, ink = -1; private boolean down, live; private final double[] aim = {0, 0, 0, 0, 1}, drawn = new double[14];

    ChandraScene(ChandraKit k) { kit = k; }

    @Override public void attach() { nothing = Gfx.nothing(); }

    @Override public void size(int w, int h) { if (w == width && h == height || w <= 0 || h <= 0) return; if (moon != null) moon.free(); width = w; height = h; px = 450. / Math.min(w, h); moon = new Gfx.Sheet(w, h, false, false); drawn[0] = -1; glBindFramebuffer(GL_FRAMEBUFFER, 0); }

    @Override public void wake() { age = 0; flight = 0; down = false; stay = 0; ink = -1; live = true; }

    @Override public boolean busy() { return live && age < SWEEP + .1 || down && flight < 1 || !down && flight > 0; }

    @Override public void touch(double x, double y) { if (down) { down = false; return; } if (flight > 0) { down = true; return; } if (Math.hypot(x - width * .5, y - height * .5) * px > 215) return; down = true; stay = 0; drift = 0; aim[4] = 0; }

    static double ease(double a, double b, double v) { double t = Math.min(Math.max((v - a) / (b - a), 0), 1); return t * t * (3 - 2 * t); }

    /** Starts and stops without a jerk. */
    private static double glide(double v) { double t = Math.min(Math.max(v, 0), 1); return t * t * t * (t * (6 * t - 15) + 10); }

    // ---- where to fly ----

    private static double[] place(double lat, double lon) {
        double x = Math.cos(lat) * Math.sin(lon - LON), z = Math.cos(lat) * Math.cos(lon - LON), y = Math.sin(lat); return new double[]{x, y * Math.cos(LAT) - z * Math.sin(LAT), z * Math.cos(LAT) + y * Math.sin(LAT)};
    }

    /** The finest view lies where the sun is just rising or setting, for there the shadows are long. Every flight goes to another place, as long as there are good ones. */
    private void choose(double[] sun) {
        double best = -1e9; int at = 0; boolean full = sun[2] > .90 || sun[2] < -.984; for (int i = 0; i < PLACES.length; i++) { double[] p = place(PLACES[i][0] * RAD, PLACES[i][1] * RAD); double e = ChandraSky.dot(p, sun), s = PLACES[i][2] - .5 * Math.max(0, .62 - p[2]); s -= full ? PLACES[i][2] < .06 ? .2 : 0 : e < .05 ? (.05 - e) * 3 : Math.abs(e - .17); if (i == last) s -= .12; if (s > best) { best = s; at = i; } }
        last = at; double[] p = place(PLACES[at][0] * RAD, PLACES[at][1] * RAD); double e = ChandraSky.dot(p, sun); aim[0] = p[0]; aim[1] = p[1]; aim[2] = full ? 0 : Math.signum(-sun[0] - 1e-9); aim[3] = e; aim[4] = 1;      // while it stays, it glides on towards the night
    }

    // ---- pictures ----

    @Override public void draw(double dt, long utc, long local, double right, double top) {
        dt = Math.min(Math.max(dt, 0), .1); live = true; double[] sun = ChandraSky.sun(utc); age += dt; clock = (clock + dt) % (100 * Math.PI); if (aim[4] == 0) choose(sun);
        if (down) { flight = Math.min(1, flight + dt / DOWN); if (flight == 1 && (stay += dt) > STAY) down = false; } else flight = Math.max(0, flight - dt / UP); if (flight > 0) drift += dt;
        picture(sun, light(sun, glide(age / SWEEP)), dimmed(sun) * (1 - ease(0, .28, age)), glide(flight), 1 - ease(.02, .42, age), dt, local, 0, 0, right, top, false);
    }

    /** The same picture for a whole minute, and moved a little with every new one, to spare the screen. */
    @Override public void ambient(long utc, long local) { live = false; flight = 0; down = false; long m = Math.floorDiv(local, 60000L); utc = Math.floorDiv(utc, 60000L) * 60000; local = m * 60000; double[] sun = ChandraSky.sun(utc); picture(sun, sun, 0, 0, 1, 9, local, Math.rint(3 * Math.sin(m * 2.4)), Math.rint(3 * Math.cos(m * 2.4)), 0, 0, true); }

    @Override public void still(long utc, long local, boolean dim) { double old = ink; if (dim) { boolean l = live; ambient(utc, local); live = l; } else { double[] sun = ChandraSky.sun(utc); picture(sun, sun, 0, 0, 0, 9, local, 0, 0, 0, 0, false); } ink = old; }

    /** How much light is left of the Moon in the always-on picture: less when it is full. The wrist comes up from the same light. */
    private static double dimmed(double[] sun) { return .30 - .14 * ease(.35, 1, (1 + sun[2]) / 2); }

    /** The wrist comes up at new Moon, and the light moves on to today's: w from 0 to 1. */
    private static double[] light(double[] sun, double w) {
        double a = Math.acos(Math.min(Math.max(-sun[2], -1), 1)), from = Math.min(a * .5, 11 * RAD), b = from + (a - from) * w, l = Math.hypot(sun[0], sun[1]) + 1e-9; return new double[]{sun[0] / l * Math.sin(b), sun[1] / l * Math.sin(b), -Math.cos(b)};
    }

    private void picture(double[] sun, double[] now, double fade, double z, double aod, double dt, long local, double sx, double sy, double right, double top, boolean dim) {
        glDisable(GL_DEPTH_TEST); glDisable(GL_BLEND); glDisable(GL_SCISSOR_TEST); glBindVertexArray(nothing); double share = (1 + sun[2]) / 2, r = FAR * Math.exp(Math.log(NEAR / FAR) * z), ax = (aim[0] + aim[2] * .011 * drift) * z, ay = aim[1] * z, night = ease(.06, -.02, aim[3]) * z;
        double earth = (.012 + .042 * (1 - ease(.0, .20, share)) + .03 * night) * (dim ? .22 : 1), gain = dim ? dimmed(sun) : 1 + (.75 - .55 * ease(.3, .8, aim[3])) * z; double[] key = {width, now[0], now[1], now[2], fade, ax, ay, r, earth, gain, sx, sy, dim ? 1 : 0, sun[0]}; boolean same = true; for (int i = 0; i < key.length; i++) if (Math.abs(key[i] - drawn[i]) > (i == 13 ? .001 : i < 4 && i > 0 && now == sun ? .001 : 1e-6)) same = false;
        if (!same) { System.arraycopy(key, 0, drawn, 0, key.length); moon.begin(CLEAR); eye(kit.moon, sx, sy).map("uSlope", 0, kit.slope).map("uHorizon", 1, kit.horizon).map("uBright", 2, kit.bright).set("uFade", fade).set("uEarth", earth).set("uGain", gain).set("uFrom", dim ? 0 : 1).set("uDay", ease(.0008, .006, share)); three(kit.moon.of("uSun"), now); three(kit.moon.of("uOld"), sun); glUniform3f(kit.moon.of("uAim"), (float) ax, (float) ay, (float) r); glDrawArrays(GL_TRIANGLES, 0, 3); }
        double dx = ax, dy = -120 / r + ay, d2 = dx * dx + dy * dy, lit = d2 < 1 && !dim && ChandraSky.dot(new double[]{dx, dy, Math.sqrt(1 - d2)}, now) > .30 ? 1 : 0; ink = ink < 0 ? lit : ink + Math.min(Math.max(lit - ink, -dt * 6), dt * 6); if (dim) ink = 0;
        glBindFramebuffer(GL_FRAMEBUFFER, 0); glViewport(0, 0, width, height); glClearColor(0, 0, 0, 1); glClear(GL_COLOR_BUFFER_BIT); double h = Hands.hour(local), m = Hands.minute(local), s = Hands.second(local); int day = Hands.day(local) - 1;
        Gfx.Program p = eye(kit.dial, sx, sy).map("uMoon", 0, moon.texture).map("uEnv", 1, kit.room).map("uBright", 2, kit.bright).map("uDates", 3, kit.date).set("uTime", clock).set("uAod", aod).set("uInk", ink).set("uGrain", dim ? 0 : ++count % 7 * 5.588).set("uStars", dim ? 0 : 1 - .8 * aod).set("uSky", right * .30, top * .30).set("uTile", day % 8, day / 8).rows("uLamp", lamp(right, top));
        glUniform4f(p.of("uHand"), (float) Math.cos(h), (float) Math.sin(h), (float) Math.cos(m), (float) Math.sin(m)); glUniform4f(p.of("uSecond"), (float) Math.cos(s), (float) Math.sin(s), (float) (s / (2 * Math.PI)), 0); glDrawArrays(GL_TRIANGLES, 0, 3); glActiveTexture(GL_TEXTURE0);
    }

    private static void three(int at, double[] v) { glUniform3f(at, (float) v[0], (float) v[1], (float) v[2]); }

    private Gfx.Program eye(Gfx.Program p, double sx, double sy) { return p.use().set("uPx", px).set("uHalf", width * .5 + sx, height * .5 + sy); }

    /** The room turns against the watch when the wrist is tilted. */
    private static double[] lamp(double right, double top) { double ax = Math.toRadians(-top * 1.25), ay = Math.toRadians(right * 1.25), ca = Math.cos(ax), sa = Math.sin(ax), cb = Math.cos(ay), sb = Math.sin(ay); return new double[]{cb, sb * sa, sb * ca, 0, ca, -sa, -sb, cb * sa, cb * ca}; }
}
