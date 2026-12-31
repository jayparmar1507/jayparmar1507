package com.akashganga.sky;

import static android.opengl.GLES30.*;

import java.io.IOException;
import java.util.HashMap;
import java.util.Map;

/** The Akash Ganga watch: the galaxy, the working solar system, the comet and the hands, with the way they leave and come back. */
final class Dial {
    static final String[] SHEETS = {"dial/galaxy.jpg", "dial/stars_0.png", "dial/stars_1.png", "dial/stars_2.png", "dial/frame.png", "dial/frame_lit.png", "dial/wedge.png", "dial/belt_0.png", "dial/belt_1.png", "dial/comet_0.png", "dial/comet_1.png", "dial/parts.png", "dial/galaxy_aod.png", "dial/frame_aod.png"};
    private static final String[] WORLDS = {"mercury", "venus", "earth", "mars", "jupiter", "saturn"};
    // mean longitude in 2000, degrees a day, perihelion, eccentricity (JPL)
    private static final double[][] PATH = {{252.25032, 4.092338796, 77.45780, .20563593}, {181.97910, 1.602130349, 131.60247, .00677672}, {100.46457, .985609119, 102.93768, .01671123}, {355.44657, .524032930, 336.05637, .09339410}, {34.39644, .083086819, 14.72848, .04838624}, {49.95424, .033470051, 92.59888, .05386179}};
    static final double NODE = 24.22;      // between the sign of Aries and its real stars, so each planet stands by its real constellation
    private static final double[] ORBIT = {34, 54, 78, 102, 133, 157}, SIZE = {5.6, 9, 11.5, 7.4, 18, 12.6}, TILT = {0, 3, 23, 25, 3, 27}, LAPS = {747, 293, 180, 96, 15, 6}, FLAT = {.003, .003, .003, .003, .0649, .098}, WIDE = {512, 1024, 512, 1024, 1536, 1024}, GAIN = {1.75, 1.30, 1.75, 1.20, 1.32, 1.36}, RICH = {0, .1, .1, -.08, .75, .25}, NIGHT = {.012, .010, .012, .012, .010, .010}, SPIN = {0, 1.05, .98, 1.05, .98, 1.31};
    private static final double[][] AIR = {{0, 0, 0}, {.30, .24, .13}, {.16, .34, .62}, {.10, .055, .04}, {.03, .025, .02}, {.03, .025, .015}};
    private final Map<String, double[]> cut = new HashMap<String, double[]>(); private final double sheetW, sheetH; private final Gfx g;
    private double hx, hy; private int blank;
    /** Clockwise turn of the galaxy picture now, in degrees, so the live sky behind it can stand exactly the same way. */
    double turn;

    Dial(Gfx g, Catalog.Files files) throws IOException {
        this.g = g; double w = 0, h = 0; for (String[] r : Catalog.rows(files.open("dial/parts.tsv"))) { if (r[0].equals("sheet")) { w = Double.parseDouble(r[1]); h = Double.parseDouble(r[2]); continue; } double[] v = new double[8]; for (int i = 0; i < 8; i++) v[i] = Double.parseDouble(r[i + 1]); cut.put(r[0], v); } sheetW = w; sheetH = h;
    }

    private static double ss(double a, double b, double x) { return Astro.smooth(a, b, x); }

    private static double part(double from, double length, double x) { return Astro.clamp((x - from) / length, 0, 1); }

    private static double soft(double t) { return 1 - Math.pow(1 - t, 3); }

    /** Runs a little past the end and settles back. */
    private static double spring(double t) { double q = t - 1; return 1 + 2.1 * q * q * q + 1.1 * q * q; }

    /** Direction of a planet from the Sun on the dial, degrees clockwise from the top. */
    static double heading(int i, double days) {
        double[] p = PATH[i]; double r = Astro.RAD, m = (p[0] - p[2] + p[1] * days) * r, e = p[3], l = p[0] + p[1] * days + ((2 * e - e * e * e / 4) * Math.sin(m) + 1.25 * e * e * Math.sin(2 * m) + 13 / 12.0 * e * e * e * Math.sin(3 * m)) / r; return 90 + NODE - l;
    }

    private void whole(String sheet, double w, double h, double angle, double x, double y, double size, double alpha, double iris) {
        if (alpha <= .003) return; g.bind(0, sheet); double a = angle * Astro.RAD; quad(g.pic.use().map("uMap", 0).set("uCut", 0, 0, 1, 1).set("uAlpha", alpha).set("uIris", iris), x, y, w * size / 2, h * size / 2, a);
    }

    private void quad(Gfx.Program p, double x, double y, double w, double h, double a) { p.set("uHalf", hx, hy).set("uAt", x, y).set("uBox", w, h).set("uTurn", Math.cos(a), Math.sin(a)); glBindVertexArray(blank); glDrawArrays(GL_TRIANGLES, 0, 6); }

    /** A piece from the shared sheet in its place on the dial, turned with the dial about its middle, or placed by itself at x, y. */
    private void piece(String name, double angle, double dx, double dy, double size, double alpha, double[] at) {
        if (alpha <= .003 || size <= .003) return; double[] c = cut.get(name); double a = angle * Astro.RAD, cx = c[4] + c[6] / 2 - 225, cy = 225 - c[5] - c[7] / 2, x = (cx * Math.cos(a) + cy * Math.sin(a)) * size + dx, y = (cy * Math.cos(a) - cx * Math.sin(a)) * size + dy; if (at != null) { x = at[0]; y = at[1]; }
        g.bind(0, "dial/parts.png"); quad(g.pic.use().map("uMap", 0).set("uCut", c[0] / sheetW, c[1] / sheetH, (c[0] + c[2]) / sheetW, (c[1] + c[3]) / sheetH).set("uAlpha", alpha).set("uIris", 1000), x, y, c[6] * size / 2, c[7] * size / 2, a);
    }

    /** Everything about one moment of the dial. */
    static final class Now {
        long local; double days, moon, leanX, leanY, wake = 9; boolean arriving, ambient; /** 1 when the watch is fully there. */ double here = 1; double time;
    }

    private void size(double hx, double hy, int blank) { this.hx = hx; this.hy = hy; this.blank = blank; }

    void prepare(long local) { double s = (local % 60000) / 1000.0; turn = (local % 86400000) / 240000.0 + 1.6 * Math.sin(s * 6 * Astro.RAD); }

    void draw(Now m, double hx, double hy, int blank) {
        size(hx, hy, blank); double s = (m.local % 60000) / 1000.0, minute = m.local / 60000 % 60, hour = m.local / 3600000 % 12, day = (m.local % 86400000) / 240000.0, w = m.time * Astro.RAD;
        double off = m.arriving ? 0 : 1 - m.here, in = m.arriving ? m.here : 1, flat = 1 - ss(0, .3, off), lx = m.leanX * flat, ly = m.leanY * flat, iris = in < .78 ? 12 + 236 * soft(part(.23, .55, in)) : 1000;
        if (in < .23) iris = -40;
        glEnable(GL_BLEND); glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA);
        // the galaxy and three layers of stars, deeper ones gliding further
        whole("dial/galaxy.jpg", 440, 440, turn, 5.5 * lx, 5.5 * ly, 1, 1 - ss(0, .5, off), iris);
        int[] beat = {13, 17, 22}; for (int j = 0; j < 3; j++) whole("dial/stars_" + j + ".png", 440, 440, day + (2 + .45 * j) * Math.sin(s * 6 * Astro.RAD), (8.5 + 1.6 * j) * lx, (8.5 + 1.6 * j) * ly, 1 + (.30 + .16 * j) * off * off, (172 + 83 * Math.sin((s * 6 * beat[j] + 120 * j) * Astro.RAD)) / 255 * (1 - ss(.10, .70, off)), iris);
        double calm = (1 - ss(0, .3, off)) * ss(.85, 1, in); meteor(s, minute, 9, .95, 20, 118, 30, 215, calm); meteor(s, minute, 38, .8, 205, 160, 10, 200, calm);
        // marks, orbits and the light that travels round them
        double fs = 1 + .24 * off * off, fa = 1 - ss(.12, .78, off), light = (s * 12 + 135 * m.leanX) * Astro.RAD; if (fa > .003) { g.bind(0, "dial/frame.png"); g.bind(1, "dial/frame_lit.png"); g.bind(2, "dial/wedge.png"); quad(g.frame.use().map("uMap", 0).map("uLit", 1).map("uWedge", 2).set("uCut", 0, 0, 1, 1).set("uAlpha", fa).set("uIris", iris).set("uLight", Math.cos(light), -Math.sin(light)), 0, 0, 225 * fs, 225 * fs, 0); }
        planets(m, s, minute, off, in, 2.4 * lx, 2.4 * ly, iris, 1);
        double date = (1 - ss(0, .3, off)) * ss(.80, .98, in); if (date > .003) g.write(String.valueOf(dayOfMonth(m.local)), 0, -201, 20, 0, 0, 60, 0, .863f, .914f, 1f, date);
        double comet = (1 - ss(0, .45, off)) * ss(.72, 1, in); whole("dial/comet_0.png", 368, 368, s * 6, 0, 0, 1 + .3 * off * off, comet, 1000); whole("dial/comet_1.png", 368, 368, s * 6, 0, 0, 1 + .3 * off * off, comet * (128 + 127 * Math.sin(s * 126 * Astro.RAD)) / 255, 1000);
        // hands: they grow out of the Sun and swing round to the time
        double q = part(.38, .50, in), swing = Finder.ease(q), grow = in < 1 ? spring(part(.38, .26, in)) : 1 + .55 * off * off, ha = (1 - ss(0, .60, off)) * ss(0, .10, in < 1 ? q : 1), ax = 45 * m.leanX, ay = 60 * m.leanY;
        double min = minute * 6 + s * .1, hr = hour * 30 + minute * .5 + s / 120; hand("hour", hr * swing, .9, 1, -2, lx, ly, ax, ay, grow, ha); hand("minute", min * swing, 1.5, 2, -3, lx, ly, ax, ay, grow, ha);
        // the Sun: a found star grows out of it, and on the way back it lights up first
        double sq = part(.15, .20, in), sun = (1 - ss(0, .42, off)) * ss(0, .35, in < 1 ? sq : 1), rise = in < 1 ? spring(sq) : 1 + .25 * off, blaze = in < 1 ? 1 + 1.1 * Math.exp(-Math.pow((in - .29) / .09, 2)) : 1;
        piece("corona_0", s * 12, 0, 0, rise * blaze, sun, null); piece("corona_1", -s * 18, 0, 0, rise * (.5 + .5 * blaze), sun, null); piece("sun", s * 6, 0, 0, rise, sun, null);
        if (in < 1) wake(m, 12 + 236 * soft(part(.23, .55, in)), part(.23, .60, in), in < .23 ? 0 : ss(.23, .27, in) * (1 - ss(.72, .86, in))); else if (m.wake < 1.1) wake(m, 220 * soft(m.wake / 1.1), m.wake / 1.1, .8 * (1 - ss(.75, 1.1, m.wake)) * (1 - ss(0, .2, off)));
    }

    static int dayOfMonth(long local) { long z = Math.floorDiv(local, 86400000L) + 719468, e = Math.floorDiv(z, 146097L), d = z - e * 146097, y = (d - d / 1460 + d / 36524 - d / 146096) / 365, n = d - (365 * y + y / 4 - y / 100), k = (5 * n + 2) / 153; return (int) (n - (153 * k + 2) / 5 + 1); }

    private void wake(Now m, double r, double age, double show) { if (show <= .003) return; glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_COLOR); g.wake.use().set("uR", r).set("uAge", age).set("uShow", show).set("uHalf", hx, hy).set("uAt", 0, 0).set("uReach", 212); glBindVertexArray(blank); glDrawArrays(GL_TRIANGLES, 0, 6); glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA); }

    private void meteor(double s, double minute, double t0, double length, double turn, double y, double x0, double x1, double show) {
        double t = (s - t0) / length; if (t <= 0 || t >= 1 || show <= 0) return; double a = (minute * 137 + turn) * Astro.RAD, cx = x0 + (x1 - x0) * t + 85 - 225, cy = 225 - y - 7; piece("meteor", a / Astro.RAD, 0, 0, 1, show * Astro.clamp(5 * t, 0, 1) * Astro.clamp(4 * (1 - t), 0, 1), new double[]{cx * Math.cos(a) + cy * Math.sin(a), cy * Math.cos(a) - cx * Math.sin(a)});
    }

    /** Polished metal drawn under twelve lights, mixed for the angle of the hand and the tilt of the wrist. */
    private void hand(String n, double a, double lift, double dx, double dy, double lx, double ly, double ax, double ay, double grow, double show) {
        if (show <= .003) return; piece(n + "_shadow", a, dx + 2 * lift * lx, dy + 2 * lift * ly, grow, show, null);
        double v = 20 + (322 + 2.6 * ax + 1.8 * ay - a) / 360; v = 12 * (v - Math.floor(v)); int j = (int) v; double f = v - j; piece(name(n, j % 12), a, -lift * lx, -lift * ly, grow, show, null); piece(name(n, (j + 1) % 12), a, -lift * lx, -lift * ly, grow, show * f, null);
    }

    private static String name(String n, int i) { return n + (i < 10 ? "_0" : "_") + i; }

    private void planets(Now m, double s, double minute, double off, double in, double x, double y, double iris, double strength) {
        float[] rad = new float[6], on = new float[6], spark = new float[6], show = new float[6]; double[] at = new double[6], big = new double[6], seen = new double[6]; double sec = minute * 60 + s;
        for (int i = 0; i < 6; i++) {
            double q = part(.31 + .035 * i, .44, in), far = off * off * (3 - 2 * off), a = heading(i, m.days) - (in < 1 ? 170 * (1 - soft(q)) : 0);
            at[i] = a; rad[i] = (float) (ORBIT[i] * (in < 1 ? Math.max(.02, spring(q)) : 1 + (.40 + .20 * i) * far)); big[i] = SIZE[i] * (in < 1 ? .25 + .75 * soft(q) : 1 + .7 * far); seen[i] = strength * (1 - ss(.16 + .05 * i, .70 + .05 * i, off)) * ss(0, .22, in < 1 ? q : 1);
            on[i] = (float) Math.IEEEremainder(a * Astro.RAD, 2 * Math.PI); spark[i] = (float) Math.IEEEremainder(-sec * LAPS[i] / 10 * Astro.RAD, 2 * Math.PI); show[i] = (float) seen[i];
        }
        if (!m.ambient) {
            g.orbit.use().floats("uRad", rad).floats("uOn", on).floats("uSpark", spark).floats("uShow", show).set("uHalf", hx, hy).set("uAt", x, y).set("uReach", 172 * (1 + 1.4 * off)); glBindVertexArray(blank); glDrawArrays(GL_TRIANGLES, 0, 6);
            double b = 1 - ss(.10, .60, off); whole("dial/belt_0.png", 250, 250, -sec * .2, x, y, 1 + .8 * off * off, b, iris); whole("dial/belt_1.png", 250, 250, -sec * .3, x, y, 1 + off * off, b, iris);
        }
        for (int i = 0; i < 6; i++) {
            double a = at[i] * Astro.RAD, px = rad[i] * Math.sin(a) + x, py = rad[i] * Math.cos(a) + y; globe(i, px, py, big[i], seen[i], a, m.ambient ? 0 : m.time);
            if (i == 2) { double k = big[2] / SIZE[2], b = a + Math.PI - m.moon; piece("moon", at[2], 0, 0, k, seen[2], new double[]{px + 17 * k * Math.sin(b), py + 17 * k * Math.cos(b)}); }
        }
    }

    private void globe(int i, double x, double y, double size, double show, double a, double time) {
        if (show <= .003) return; double lean = .8 * TILT[i] * Astro.RAD, el = (i == 5 ? 19 : 8) * Astro.RAD; double[] z = {Math.sin(lean) * Math.cos(el), Math.cos(lean) * Math.cos(el), Math.sin(el)}, e = Astro.unit(new double[]{-z[2] * z[0], -z[2] * z[1], 1 - z[2] * z[2]}), b = Astro.cross(z, e), sun = Astro.unit(new double[]{-Math.sin(a) * .80, -Math.cos(a) * .80, i == 5 ? 2.0 : .62});
        g.bind(0, WORLDS[i] + ".jpg"); g.bind(1, "ring.png");
        g.ball.use().map("uMap", 0).map("uRings", 1).set("uFine", 1).set("uR", size).set("uFlat", FLAT[i]).set("uSpin", 2.2 + SPIN[i] * time % (2 * Math.PI)).set("uShow", show).set("uWide", WIDE[i]).set("uMoon", 0).set("uRing", i == 5 ? 1 : 0).set("uGain", GAIN[i]).set("uRich", RICH[i]).set("uNight", NIGHT[i]).set("uSun", sun[0], sun[1], sun[2]).set("uAir", AIR[i][0], AIR[i][1], AIR[i][2]).rows("uAxes", new double[]{e[0], e[1], e[2], b[0], b[1], b[2], z[0], z[1], z[2]}).many("uMates", 4, NONE)
            .set("uHalf", hx, hy).set("uAt", x, y).set("uReach", size * (i == 5 ? 2.42 : 1.12)); glBindVertexArray(blank); glDrawArrays(GL_TRIANGLES, 0, 6);
    }

    private static final float[] NONE = new float[16];

    /** The always-on picture: dim, still, the galaxy's brightest clouds, the marks and the time. */
    void ambient(Now m, double hx, double hy, int blank) {
        size(hx, hy, blank); double day = (m.local % 86400000) / 240000.0, minute = m.local / 60000 % 60, hour = m.local / 3600000 % 12; glEnable(GL_BLEND); glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA);
        whole("dial/galaxy_aod.png", 440, 440, day, 0, 0, 1, 1, 1000); whole("dial/frame_aod.png", 450, 450, 0, 0, 0, 1, 1, 1000); planets(m, 0, minute, 0, 1, 0, 0, 1000, .51); piece("hour_aod", hour * 30 + minute * .5, 0, 0, 1, 1, null); piece("minute_aod", minute * 6, 0, 0, 1, 1, null); piece("sun", 0, 0, 0, 1, .47, null);
    }
}
