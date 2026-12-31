package com.akashganga.sky;

import static android.opengl.GLES30.*;

import java.io.IOException;
import java.util.HashMap;
import java.util.Map;

/** The Akash Ganga watch: a galaxy under glass, the planets as jewels on gold wires round the Sun, tonight's Moon, cut stones, polished hands and a comet that runs in a gold ring. */
final class Dial {
    static final String[] SHEETS = {"dial/deep.jpg", "dial/room.png", "dial/stars_0.png", "dial/stars_1.png", "dial/stars_2.png", "dial/belt_0.png", "dial/belt_1.png", "dial/parts.png", "signs.png", "moon_s.jpg", "dial/galaxy_aod.png", "dial/frame_aod.png"};
    /** Places something can step forward from: the six planets by number, the Moon, and the Sun in the middle for everything else. */
    static final int MOON = 6, MIDDLE = 7;
    private static final String[] WORLDS = {"mercury", "venus", "earth", "mars", "jupiter", "saturn"};
    // mean longitude in 2000, degrees a day, perihelion, eccentricity (JPL)
    private static final double[][] PATH = {{252.25032, 4.092338796, 77.45780, .20563593}, {181.97910, 1.602130349, 131.60247, .00677672}, {100.46457, .985609119, 102.93768, .01671123}, {355.44657, .524032930, 336.05637, .09339410}, {34.39644, .083086819, 14.72848, .04838624}, {49.95424, .033470051, 92.59888, .05386179}};
    static final double NODE = 23.86;      // between the sign of Aries and its real stars, so each planet stands by its real constellation
    private static final double RING = 188.6, PINS = 194.2, SIGNS = 205.4, UNIT = 225;
    private static final double[] ORBIT = {33, 46, 61, 78, 101, 131.6}, SIZE = {4.6, 6.6, 7.2, 5.8, 13.2, 9.8}, TILT = {0, 3, 23, 25, 3, 27}, LAPS = {747, 293, 180, 96, 15, 6}, FLAT = {.003, .003, .003, .003, .0649, .098}, WIDE = {512, 1024, 512, 1024, 1536, 1024}, GAIN = {1.75, 1.30, 1.75, 1.20, 1.32, 1.36}, RICH = {0, .1, .1, -.08, .75, .25}, NIGHT = {.012, .010, .012, .012, .010, .010}, SPIN = {0, 1.05, .98, 1.05, .98, 1.31};
    private static final double[][] AIR = {{0, 0, 0}, {.30, .24, .13}, {.16, .34, .62}, {.10, .055, .04}, {.03, .025, .02}, {.03, .025, .015}};
    private final Map<String, double[]> cut = new HashMap<String, double[]>(); private final double sheetW, sheetH; private final Gfx g;
    private double hx, hy; private int blank;
    /** Clockwise turn of the galaxy picture now, in degrees, so the live sky behind it can stand exactly the same way. */
    double turn;
    /** Where the jewel that steps forward is just now, and its size: the object in the sky grows out of it. */
    double liftX, liftY, liftR;

    Dial(Gfx g, Catalog.Files files) throws IOException {
        this.g = g; double w = 0, h = 0; for (String[] r : Catalog.rows(files.open("dial/parts.tsv"))) { if (r[0].equals("sheet")) { w = Double.parseDouble(r[1]); h = Double.parseDouble(r[2]); continue; } double[] v = new double[8]; for (int i = 0; i < 8; i++) v[i] = Double.parseDouble(r[i + 1]); cut.put(r[0], v); } sheetW = w; sheetH = h;
    }

    private static double ss(double a, double b, double x) { return Astro.smooth(a, b, x); }

    /** Starts and stops without a jerk. */
    static double glide(double t) { t = Astro.clamp(t, 0, 1); return t * t * t * (t * (6 * t - 15) + 10); }

    /** Direction of a planet from the Sun on the dial, degrees clockwise from the top, where the sign of Aries begins. */
    static double heading(int i, double days) {
        double[] p = PATH[i]; double r = Astro.RAD, m = (p[0] - p[2] + p[1] * days) * r, e = p[3], l = p[0] + p[1] * days + ((2 * e - e * e * e / 4) * Math.sin(m) + 1.25 * e * e * Math.sin(2 * m) + 13 / 12.0 * e * e * e * Math.sin(3 * m)) / r; return l - NODE;
    }

    private void whole(String sheet, double w, double angle, double x, double y, double size, double alpha, double clip) {
        if (alpha <= .003) return; g.bind(0, sheet); quad(g.pic.use().map("uMap", 0).set("uCut", 0, 0, 1, 1).set("uAlpha", alpha).set("uClip", clip), x, y, w * size / 2, w * size / 2, angle * Astro.RAD);
    }

    private void quad(Gfx.Program p, double x, double y, double w, double h, double a) { p.set("uHalf", hx, hy).set("uAt", x, y).set("uBox", w, h).set("uTurn", Math.cos(a), Math.sin(a)); glBindVertexArray(blank); glDrawArrays(GL_TRIANGLES, 0, 6); }

    /** A piece from the shared sheet, turned clockwise about its own middle. */
    private void piece(String name, double angle, double x, double y, double size, double alpha, double clip) {
        if (alpha <= .003 || size <= .003) return; double[] c = cut.get(name); g.bind(0, "dial/parts.png"); quad(g.pic.use().map("uMap", 0).set("uCut", c[0] / sheetW, c[1] / sheetH, (c[0] + c[2]) / sheetW, (c[1] + c[3]) / sheetH).set("uAlpha", alpha).set("uClip", clip), x, y, c[6] * size / 2, c[7] * size / 2, angle * Astro.RAD);
    }

    private void spot(Gfx.Program p, double x, double y, double reach) { p.set("uHalf", hx, hy).set("uAt", x, y).set("uReach", reach); glBindVertexArray(blank); glDrawArrays(GL_TRIANGLES, 0, 6); }

    private void band(Gfx.Program p, double x, double y, double rad, double half) { p.set("uHalf", hx, hy).set("uAt", x, y).set("uRad", rad).set("uBand", half); glBindVertexArray(blank); glDrawArrays(GL_TRIANGLE_STRIP, 0, Jewels.BAND); }

    /** Everything about one moment of the dial. */
    static final class Now {
        long local; double days, moon, moonSign, leanX, leanY, wake = 9; boolean arriving, ambient; /** 1 when the watch is fully there. */ double here = 1; double time;
        /** What steps forward: from which place, how large it becomes, how much of it the sky already draws. */
        int lift = MIDDLE; double grown = 60, taken; boolean lifted;
        /** Seconds since the top button brought the watch back. */
        double pressed = 9;
    }

    // ---- what stays the same through one picture ----
    private Now m; private double s, minute, hour, op, lx, ly, sec, zoom, fromX, fromY, toX, toY, far, ring; private final double[] lamp = new double[9]; private double shine;

    void prepare(long local) { double s = (local % 60000) / 1000.0; turn = (local % 86400000) / 240000.0 + 1.6 * Math.sin(s * 6 * Astro.RAD); }

    /** 0 the watch is closed, 1 it has opened to the sky. */
    static double open(boolean arriving, double here) { return arriving ? 1 - glide(here / Stage.SHUT) : glide(1 - here); }

    private void moment(Now m, double hx, double hy, int blank) {
        this.m = m; this.hx = hx; this.hy = hy; this.blank = blank; s = m.ambient ? 0 : (m.local % 60000) / 1000.0; minute = m.local / 60000 % 60; hour = m.local / 3600000 % 12; sec = minute * 60 + s; op = m.ambient ? 0 : open(m.arriving, m.here); double calm = 1 - ss(0, .5, op); lx = m.ambient ? 0 : m.leanX * calm; ly = m.ambient ? 0 : m.leanY * calm;
        far = 1 - ss(.40, .80, op); ring = 1 + 1.15 * op * op + .12 * op; shine = m.ambient ? 0 : 1 - ss(0, .35, op);
        // the lamps: they lean with the wrist and are never quite still
        double z = m.ambient ? .2 : .45 * Math.sin(m.time * .42 + .4), x = m.ambient ? 0 : -.46 * m.leanY, y = m.ambient ? 0 : .46 * m.leanX, cz = Math.cos(z), sz = Math.sin(z), cx = Math.cos(x), sx = Math.sin(x), cy = Math.cos(y), sy = Math.sin(y);
        double[] a = {cy, 0, sy, sx * sy, cx, -sx * cy, -cx * sy, sx, cx * cy}; for (int i = 0; i < 3; i++) { lamp[i] = cz * a[i] - sz * a[3 + i]; lamp[3 + i] = sz * a[i] + cz * a[3 + i]; lamp[6 + i] = a[6 + i]; }
        double[] b = seat(m.lift); fromX = b[0]; fromY = b[1]; double t = Finder.ease(op); toX = b[0] * (1 - t); toY = b[1] * (1 - t) + (m.lifted ? Scene.UP * t : 0); liftX = toX; liftY = toY; liftR = b[2] * Math.pow(m.grown / b[2], op); zoom = Math.pow(m.lift == MOON ? 5 : Astro.clamp(m.grown / b[2], 4.5, 9), op);
    }

    /** Middle and size of a jewel on the dial. */
    double[] seat(int i) { if (i == MIDDLE) return new double[]{2.4 * lx, 2.4 * ly, 12.4}; if (i == MOON) return new double[]{1.2 * lx, 1.2 * ly - 104, 26.5}; double a = heading(i, m == null ? 0 : m.days) * Astro.RAD; return new double[]{ORBIT[i] * Math.sin(a) + 2.4 * lx, ORBIT[i] * Math.cos(a) + 2.4 * ly, SIZE[i]}; }

    private double flyX(double x) { return toX + (x - fromX) * zoom; }

    private double flyY(double y) { return toY + (y - fromY) * zoom; }

    private Gfx.Program lit(Gfx.Program p) { g.bind(3, "dial/room.png"); return p.use().map("uRoom", 3).rows("uLamp", lamp).set("uPx", 1 / g.scale).set("uDim", m.ambient ? 1 : 0).set("uComet", Math.sin(s * 6 * Astro.RAD) * RING / UNIT, Math.cos(s * 6 * Astro.RAD) * RING / UNIT, shine); }

    private void shadow(double x, double y, double size, double show) { if (show > .01) spot(g.shadow.use().set("uSize", size).set("uShow", show), x, y, size * 1.6); }

    void draw(Now m, double hx, double hy, int blank) { under(m, hx, hy, blank); over(); }

    /** The dial up to the stones. What steps forward out of it is drawn after this, and the hands after that. */
    void under(Now m, double hx, double hy, int blank) {
        moment(m, hx, hy, blank); double day = (m.local % 86400000) / 240000.0, clip = RING * ring, sky = 1 - ss(0, .5, op); glEnable(GL_BLEND); glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA);
        double dark = 1 - ss(.02, .5, op); if ((op > 0 || m.arriving) && dark > .003) band(g.ink.use().set("uShow", dark), 0, 0, clip + 160, 160);
        // the galaxy, and three layers of stars at their own depths
        double rise = m.wake < 1.6 ? .35 + .9 * m.wake : 9, r = turn * Astro.RAD; g.bind(0, "dial/deep.jpg"); if (sky > .003) spot(lit(g.well).map("uMap", 0).set("uTurn", Math.cos(r), Math.sin(r)).set("uSlip", 6.5 * lx, 6.5 * ly).set("uCut", clip).set("uShow", sky).set("uZoom", 1).set("uRise", rise), 0, 0, clip + 1);
        int[] beat = {13, 17, 22}; for (int j = 0; j < 3; j++) whole("dial/stars_" + j + ".png", 440, day + (2 + .45 * j) * Math.sin(s * 6 * Astro.RAD), (8.5 + 1.8 * j) * lx, (8.5 + 1.8 * j) * ly, 1 + (.30 + .16 * j) * op * op, (172 + 83 * Math.sin((s * 6 * beat[j] + 120 * j) * Astro.RAD)) / 255 * (1 - ss(.04, .40, op)), clip);
        double calm = 1 - ss(0, .3, op); meteor(9, .95, 20, 118, 30, 215, calm); meteor(38, .8, 205, 160, 10, 200, calm);
        orrery();
        moon();
        rim(1 - ss(.22, .70, op), sec);
        stones();
        glBlendFunc(GL_ONE, GL_ONE); double c = s * 6 * Astro.RAD; if (shine > .003) spot(g.spark.use().set("uShow", shine), Math.sin(c) * clip, Math.cos(c) * clip, 38); glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA);
    }

    /** The hands, and the light that runs over the glass. */
    void over() {
        double show = 1 - ss(.12, .46, op); if (show > .003) hands(show);
        if (!m.ambient && m.wake < 1.1) wake(220 * (1 - Math.pow(1 - m.wake / 1.1, 3)), m.wake / 1.1, .8 * (1 - ss(.75, 1.1, m.wake)) * (1 - ss(0, .2, op)));
        if (m.pressed < 1.2) { glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_COLOR); spot(g.wave.use().set("uAge", m.pressed / 1.2), 0, 0, 216); glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA); }
    }

    private void hands(double show) {
        double grow = 1 + 2.4 * op * op + .3 * op, z = minute * 6 + s * .1, h = hour * 30 + minute * .5 + s / 120; hand(h, .480, .0400, .120, .013, -.022, -.9 * lx, -.9 * ly, grow, show); hand(z, .725, .0310, .140, .018, -.030, -1.6 * lx, -1.6 * ly, grow, show);
        spot(lit(g.hub).set("uShow", show).set("uGrow", grow).set("uTime", m.ambient ? 0 : m.time), -1.8 * lx, -1.8 * ly, 20 * grow);
    }

    private void hand(double angle, double length, double half, double tail, double fallX, double fallY, double x, double y, double grow, double show) {
        double a = angle * Astro.RAD; lit(g.hand).set("uShape", length, half, tail, 0).set("uTurn", Math.cos(a), Math.sin(a)).set("uFall", fallX, fallY).set("uGrow", grow).set("uShow", show).set("uHalf", hx, hy).set("uAt", x, y); glBindVertexArray(blank); glDrawArrays(GL_TRIANGLES, 0, 6);
    }

    static int dayOfMonth(long local) { long z = Math.floorDiv(local, 86400000L) + 719468, e = Math.floorDiv(z, 146097L), d = z - e * 146097, y = (d - d / 1460 + d / 36524 - d / 146096) / 365, n = d - (365 * y + y / 4 - y / 100), k = (5 * n + 2) / 153; return (int) (n - (153 * k + 2) / 5 + 1); }

    private void wake(double r, double age, double show) { if (show <= .003) return; glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_COLOR); g.wake.use().set("uR", r).set("uAge", age).set("uShow", show).set("uHalf", hx, hy).set("uAt", 0, 0).set("uReach", 212); glBindVertexArray(blank); glDrawArrays(GL_TRIANGLES, 0, 6); glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA); }

    private void meteor(double t0, double length, double turn, double y, double x0, double x1, double show) {
        double t = (s - t0) / length; if (t <= 0 || t >= 1 || show <= 0) return; double a = (minute * 137 + turn) * Astro.RAD, cx = x0 + (x1 - x0) * t + 85 - 225, cy = 225 - y - 7; piece("meteor", a / Astro.RAD, cx * Math.cos(a) + cy * Math.sin(a), cy * Math.cos(a) - cx * Math.sin(a), 1, show * Astro.clamp(5 * t, 0, 1) * Astro.clamp(4 * (1 - t), 0, 1), RING * ring);
    }

    /** The Sun, the planets on their wires and the belt of small rocks. When something steps forward the whole of it flies past. */
    private void orrery() {
        if (far <= .003) return; double x = flyX(2.4 * lx), y = flyY(2.4 * ly), sun = far * (m.lift == MIDDLE ? 1 - m.taken : 1), clip = op > 0 ? 1000 : RING;
        double heat = sun * (1 - ss(.25, .75, op)) * (m.ambient ? .30 : 1); piece("corona_0", s * 12, x, y, zoom * .92, heat, clip); piece("corona_1", -s * 18, x, y, zoom * .92, heat, clip); if (!m.ambient) { double b = .85 * (1 - ss(.06, .30, op)); whole("dial/belt_0.png", 250, -sec * .2, x, y, .76 * zoom, b, clip); whole("dial/belt_1.png", 250, -sec * .3, x, y, .76 * zoom, b, clip); wires(x, y); }
        piece("sun", s * 6, x, y, zoom * .89, sun * (m.ambient ? .47 : 1), clip);
        for (int i = 0; i < 6; i++) {
            double[] p = seat(i); double a = heading(i, m.days) * Astro.RAD, px = flyX(p[0]), py = flyY(p[1]), size = p[2] * zoom, show = far * (m.lift == i && m.taken > .998 ? 0 : 1); if (Math.hypot(px, py) > 240 + 2.4 * size) continue;
            if (!m.ambient) shadow(px + 2.6 * zoom, py - 4.2 * zoom, size, .55 * show * (1 - ss(.2, .6, op))); globe(i, px, py, size, show * (m.ambient ? .51 : 1), a, m.ambient ? 0 : m.time);
            if (i == 2) { double b = a + Math.PI + m.moon; piece("moon", a / Astro.RAD, px + 11.5 * zoom * Math.sin(b), py + 11.5 * zoom * Math.cos(b), .36 * zoom, show * (m.ambient ? .5 : 1), 1000); }
        }
    }

    private void wires(double x, double y) { for (int i = 0; i < 6; i++) { double thick = .50 * Math.min(zoom, 2.6), a = heading(i, m.days) * Astro.RAD; band(lit(g.wire).set("uThick", thick).set("uShow", far).set("uOn", Math.IEEEremainder(a, 2 * Math.PI)).set("uSpark", Math.IEEEremainder(-sec * LAPS[i] / 10 * Astro.RAD, 2 * Math.PI)), x, y, ORBIT[i] * zoom, thick + 6); } }

    /** Tonight's Moon in its gold setting, lit from the side it is really lit from. */
    private void moon() {
        boolean up = m.lift == MOON; double show = 1 - ss(.08, .45, op), grow = up ? zoom : 1 + 2.1 * op, x = up ? liftX : 1.2 * lx * grow, y = up ? liftY : (1.2 * ly - 104) * grow; if (show > .003 && !m.ambient) setting(x, y, grow, show);
        double ball = !up ? show : m.taken > .998 ? 0 : 1; if (m.ambient) band(g.ink.use().set("uShow", 1), x, y, 15.5, 15.5); if (ball > .003) sphere(x, y, up ? liftR : 26.5 * grow, ball * (m.ambient ? .42 : 1));
    }

    private void setting(double x, double y, double grow, double show) { spot(lit(g.rim).set("uShow", show).set("uGrow", grow), x, y, 50 * grow); }

    private void sphere(double x, double y, double size, double show) {
        double e = m.moon; double[] sun = Astro.unit(new double[]{Math.sin(e), .10, -Math.cos(e)}); g.bind(0, "moon_s.jpg"); g.bind(1, "ring.png");
        g.ball.use().map("uMap", 0).map("uRings", 1).set("uFine", 1).set("uR", size).set("uFlat", 0).set("uSpin", 0).set("uShow", show).set("uWide", 512).set("uMoon", 1).set("uRing", 0).set("uGain", 1.45).set("uRich", 0).set("uNight", .022).set("uSun", sun[0], sun[1], sun[2]).set("uAir", 0, 0, 0).rows("uAxes", new double[]{0, 0, 1, 1, 0, 0, 0, 1, 0}).many("uMates", 4, NONE); spot(g.ball, x, y, size * 1.08);
    }

    /** What stands on the black round the well: the pins, the signs, the date and the gold ring. */
    private void rim(double show, double sec) {
        if (show > .003) {
            int sign = (int) (((m.moonSign % 360) + 360) % 360 / 30); band(lit(g.pins).set("uShow", show).set("uGrow", ring).set("uPearl", m.ambient ? -999 : m.moonSign * Astro.RAD), 0, 0, PINS * ring, 5 * ring);
            g.bind(0, "signs.png"); lit(g.signs).map("uMap", 0).set("uShow", show).set("uGrow", ring).set("uSign", m.ambient ? -1 : sign).set("uTall", 17); band(g.signs, 0, 0, SIGNS * ring, 9 * ring);
            if (!m.ambient) g.write(String.valueOf(dayOfMonth(m.local)), 0, -171, 21, 0, 0, 60, 0, .87f, .93f, 1f, show * (1 - ss(0, .3, op)));
        }
        double gold = 1 - ss(.35, .95, op); if (gold > .003) band(lit(g.gold).set("uSec", s * 6 * Astro.RAD).set("uTail", shine).set("uShow", gold).set("uGrow", ring), 0, 0, RING * ring, 12 * ring);
    }

    private void stones() {
        float[] go = new float[12], seen = new float[12]; for (int i = 0; i < 12; i++) { int h = i < 2 ? 0 : i < 7 ? i - 1 : i; double q = Astro.clamp(op * 1.9 - .025 * (h * 5 % 12), 0, 1); go[i] = (float) (1 + .30 * op * op + .85 * q * q); seen[i] = (float) (1 - ss(.45, 1, q)); }
        if (op < .8) { lit(g.stone).floats("uGo", go).floats("uSeen", seen).set("uHalf", hx, hy).set("uAt", 0, 0); glBindVertexArray(blank); glDrawArraysInstanced(GL_TRIANGLES, 0, 6, 12); }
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
        moment(m, hx, hy, blank); glEnable(GL_BLEND); glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA); whole("dial/galaxy_aod.png", 440, (m.local % 86400000) / 240000.0, 0, 0, 1, 1, 1000);
        glBlendFunc(GL_ONE, GL_ONE); whole("dial/frame_aod.png", 450, 0, 0, 0, 1, 1, 1000); glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA); double a = m.moonSign * Astro.RAD; piece("moon", 0, PINS * Math.sin(a), PINS * Math.cos(a), .5, .45, 1000);
        orrery(); moon(); hands(1);
    }

    /** The parts of the always-on picture that never change, for the sheet dial/frame_aod.png. */
    void frame(Now m, double hx, double hy, int blank) { moment(m, hx, hy, blank); glEnable(GL_BLEND); glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA); wires(0, 0); setting(0, -104, 1, 1); rim(1, 0); stones(); }
}
