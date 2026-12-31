package com.akashganga.sky;

import static android.opengl.GLES30.*;

/** The Akash Ganga watch: a galaxy under glass, the planets on light orbits round the Sun, slim ice-blue marks and bronze-gold constellations round the edge, polished hands and a comet that runs the seconds. */
final class Dial {
    static final String[] SHEETS = {"dial/galaxy.jpg", "dial/room.png", "dial/stars_0.png", "dial/stars_1.png", "dial/stars_2.png", "dial/frame.png", "dial/frame_lit.png", "dial/wedge.png", "dial/comet_0.png", "dial/comet_1.png", "dial/corona_0.png", "dial/corona_1.png", "dial/sun.png", "dial/belt_0.png", "dial/belt_1.png", "dial/meteor.png", "moon_s.jpg", "dial/galaxy_aod.png", "dial/frame_aod.png"};
    /** Places something can step forward from: the six planets by number, the Moon, and the Sun in the middle for everything else. */
    static final int MOON = 6, MIDDLE = 7;
    private static final String[] WORLDS = {"mercury", "venus", "earth", "mars", "jupiter", "saturn"};
    // mean longitude in 2000, degrees a day, perihelion, eccentricity (JPL)
    private static final double[][] PATH = {{252.25032, 4.092338796, 77.45780, .20563593}, {181.97910, 1.602130349, 131.60247, .00677672}, {100.46457, .985609119, 102.93768, .01671123}, {355.44657, .524032930, 336.05637, .09339410}, {34.39644, .083086819, 14.72848, .04838624}, {49.95424, .033470051, 92.59888, .05386179}};
    static final double NODE = 23.86;      // between the sign of Aries and its real stars, so each planet stands by its real constellation
    private static final double RING = 183, COMET = 170.7, UNIT = 225;
    /** Middle and size of the comet's picture when its head is at the top. */
    private static final double[] TRAIL = {-72, 60, 212, 248};
    private static final double[] ORBIT = {34, 54, 78, 102, 133, 152}, SIZE = {5.6, 9, 11.5, 7.4, 18, 12.6}, TILT = {0, 3, 23, 25, 3, 27}, LAPS = {747, 293, 180, 96, 15, 6}, FLAT = {.003, .003, .003, .003, .0649, .098}, WIDE = {512, 1024, 512, 1024, 1536, 1024}, GAIN = {1.75, 1.30, 1.75, 1.20, 1.32, 1.36}, RICH = {0, .1, .1, -.08, .75, .25}, NIGHT = {.012, .010, .012, .012, .010, .010}, SPIN = {0, 1.05, .98, 1.05, .98, 1.31};
    private static final double[][] AIR = {{0, 0, 0}, {.30, .24, .13}, {.16, .34, .62}, {.10, .055, .04}, {.03, .025, .02}, {.03, .025, .015}};
    private final Gfx g;
    private double hx, hy; private int blank;
    /** Clockwise turn of the galaxy picture now, in degrees, so the live sky behind it can stand exactly the same way. */
    double turn;
    /** Where the jewel that steps forward is just now, and its size: the object in the sky grows out of it. */
    double liftX, liftY, liftR;

    Dial(Gfx g) { this.g = g; }


    private static double ss(double a, double b, double x) { return Astro.smooth(a, b, x); }

    /** Starts and stops without a jerk. */
    static double glide(double t) { t = Astro.clamp(t, 0, 1); return t * t * t * (t * (6 * t - 15) + 10); }

    /** Direction of a planet from the Sun on the dial, degrees clockwise from the top. The signs run the other way round from three o'clock, where Aries begins, as they do in the sky seen from the north. */
    static double heading(int i, double days) {
        double[] p = PATH[i]; double r = Astro.RAD, m = (p[0] - p[2] + p[1] * days) * r, e = p[3], l = p[0] + p[1] * days + ((2 * e - e * e * e / 4) * Math.sin(m) + 1.25 * e * e * Math.sin(2 * m) + 13 / 12.0 * e * e * e * Math.sin(3 * m)) / r; return 90 + NODE - l;
    }

    private void whole(String sheet, double w, double angle, double x, double y, double size, double alpha, double clip) {
        if (alpha <= .003) return; g.bind(0, sheet); quad(g.pic.use().map("uMap", 0).set("uCut", 0, 0, 1, 1).set("uAlpha", alpha).set("uClip", clip), x, y, w * size / 2, w * size / 2, angle * Astro.RAD);
    }

    private void quad(Gfx.Program p, double x, double y, double w, double h, double a) { p.set("uHalf", hx, hy).set("uAt", x, y).set("uBox", w, h).set("uTurn", Math.cos(a), Math.sin(a)); glBindVertexArray(blank); glDrawArrays(GL_TRIANGLES, 0, 6); }

    private void spot(Gfx.Program p, double x, double y, double reach) { p.set("uHalf", hx, hy).set("uAt", x, y).set("uReach", reach); glBindVertexArray(blank); glDrawArrays(GL_TRIANGLES, 0, 6); }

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
        double[] b = seat(m.lift); fromX = b[0]; fromY = b[1]; double t = Finder.ease(op); toX = b[0] * (1 - t); toY = b[1] * (1 - t) + (m.lifted ? Scene.UP * t : 0); liftX = toX; liftY = toY; liftR = b[2] * Math.pow(m.grown / b[2], op); zoom = Math.pow(Astro.clamp(m.grown / b[2], 3.6, 8), op);
    }

    /** Middle and size of a jewel on the dial. */
    double[] seat(int i) { if (i == MIDDLE) return new double[]{0, 0, 10.4}; if (i == MOON) { double[] e = seat(2); double b = heading(2, m == null ? 0 : m.days) * Astro.RAD + Math.PI - (m == null ? 0 : m.moon); return new double[]{e[0] + 17.5 * Math.sin(b), e[1] + 17.5 * Math.cos(b), 3.9}; } double a = heading(i, m == null ? 0 : m.days) * Astro.RAD; return new double[]{ORBIT[i] * Math.sin(a) + (2.0 + .35 * i) * lx, ORBIT[i] * Math.cos(a) + (2.0 + .35 * i) * ly, SIZE[i]}; }

    private double flyX(double x) { return toX + (x - fromX) * zoom; }

    private double flyY(double y) { return toY + (y - fromY) * zoom; }

    private Gfx.Program lit(Gfx.Program p) { g.bind(3, "dial/room.png"); return p.use().map("uRoom", 3).rows("uLamp", lamp).set("uPx", 1 / g.scale).set("uDim", m.ambient ? 1 : 0).set("uComet", Math.sin(s * 6 * Astro.RAD) * COMET / UNIT, Math.cos(s * 6 * Astro.RAD) * COMET / UNIT, shine); }

    private void shadow(double x, double y, double size, double show) { if (show > .01) spot(g.shadow.use().set("uSize", size).set("uShow", show), x, y, size * 1.6); }

    void draw(Now m, double hx, double hy, int blank) { under(m, hx, hy, blank); over(); }

    /** The dial up to the marks. What steps forward out of it is drawn after this, and the hands after that. */
    void under(Now m, double hx, double hy, int blank) {
        moment(m, hx, hy, blank); double day = (m.local % 86400000) / 240000.0, sky = 1 - ss(0, .5, op); glEnable(GL_BLEND); glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA);
        double rise = m.wake < 1.6 ? .35 + .9 * m.wake : 9, r = turn * Astro.RAD; g.bind(0, "dial/galaxy.jpg"); if (sky > .003) spot(lit(g.well).map("uMap", 0).set("uTurn", Math.cos(r), Math.sin(r)).set("uSlip", 6.5 * lx, 6.5 * ly).set("uCut", 221).set("uShow", sky).set("uZoom", 1).set("uRise", rise), 0, 0, 222);      // its black covers the live sky right up to the bezel
        int[] beat = {13, 17, 22}; for (int j = 0; j < 3; j++) whole("dial/stars_" + j + ".png", 440, day + (2 + .45 * j) * Math.sin(s * 6 * Astro.RAD), (8.5 + 1.8 * j) * lx, (8.5 + 1.8 * j) * ly, 1 + (.30 + .16 * j) * op * op, (172 + 83 * Math.sin((s * 6 * beat[j] + 120 * j) * Astro.RAD)) / 255 * (1 - ss(.04, .40, op)), RING);
        double calm = 1 - ss(0, .3, op); meteor(9, .95, 20, 118, 30, 215, calm); meteor(38, .8, 205, 160, 10, 200, calm);
        rim(1 - ss(.22, .74, op)); comet(); orrery();
    }

    /** The comet that runs the seconds. Its picture holds only the part of the circle that it covers. */
    private void comet() {
        double show = m.ambient ? 0 : 1 - ss(0, .45, op); if (show <= .003) return;
        for (int i = 0; i < 2; i++) { g.bind(0, "dial/comet_" + i + ".png"); double a = s * 6 * Astro.RAD, x = TRAIL[0] * ring, y = TRAIL[1] * ring; quad(g.pic.use().map("uMap", 0).set("uCut", 0, 0, 1, 1).set("uAlpha", show * (i == 0 ? 1 : .5 + .5 * Math.sin(s * 126 * Astro.RAD))).set("uClip", 214), x * Math.cos(a) + y * Math.sin(a), y * Math.cos(a) - x * Math.sin(a), TRAIL[2] * ring / 2, TRAIL[3] * ring / 2, a); }
    }

    /** The hands and the Sun they turn on, and the light that runs over the glass. */
    void over() {
        double show = 1 - ss(.12, .46, op); if (show > .003) { double grow = 1 + 2.0 * op * op + .3 * op, z = minute * 6 + s * .1, h = hour * 30 + minute * .5 + s / 120; hand(h, .505, .0480, .085, .013, -.022, -.9 * lx, -.9 * ly, grow, show); hand(z, .755, .0420, .105, .018, -.030, -1.6 * lx, -1.6 * ly, grow, show); }
        sun();
        if (!m.ambient && m.wake < 1.1) wake(220 * (1 - Math.pow(1 - m.wake / 1.1, 3)), m.wake / 1.1, .8 * (1 - ss(.75, 1.1, m.wake)) * (1 - ss(0, .2, op)));
        if (m.pressed < 1.2) { glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_COLOR); spot(g.wave.use().set("uAge", m.pressed / 1.2), 0, 0, 216); glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA); }
    }

    private void hand(double angle, double length, double half, double tail, double fallX, double fallY, double x, double y, double grow, double show) {
        double a = angle * Astro.RAD; lit(g.hand).set("uShape", length, half, tail, 0).set("uTurn", Math.cos(a), Math.sin(a)).set("uFall", fallX, fallY).set("uGrow", grow).set("uShow", show).set("uHalf", hx, hy).set("uAt", x, y); glBindVertexArray(blank); glDrawArrays(GL_TRIANGLES, 0, 6);
    }

    /** The burning Sun. What is no planet steps forward out of it. */
    private void sun() {
        double show = far * (m.lift == MIDDLE ? 1 - m.taken : 1), x = flyX(0), y = flyY(0); if (show <= .003 || Math.hypot(x, y) > 330) return; double size = 10.4 * Math.min(zoom, 5), near = m.lift == MIDDLE ? ss(0, .25, op) : 0;
        double heat = m.ambient ? 0 : show * (1 - ss(.25, .75, op)); whole("dial/corona_0.png", 128, s * 12, x, y, zoom, heat, 1000); whole("dial/corona_1.png", 128, -s * 18, x, y, zoom, heat, 1000);
        whole("dial/sun.png", 28, s * 6, x, y, zoom, show * (1 - near) * (m.ambient ? .47 : 1), 1000);
        if (near > 0) spot(g.sun.use().set("uR", size).set("uTime", m.time * .9 + 20).set("uShow", show * near).set("uCool", 0).set("uFine", 1).many("uHue", 3, HUES), x, y, size * 2.2);
    }

    private static final float[] HUES = Scene.hues(.72);

    static int dayOfMonth(long local) { long z = Math.floorDiv(local, 86400000L) + 719468, e = Math.floorDiv(z, 146097L), d = z - e * 146097, y = (d - d / 1460 + d / 36524 - d / 146096) / 365, n = d - (365 * y + y / 4 - y / 100), k = (5 * n + 2) / 153; return (int) (n - (153 * k + 2) / 5 + 1); }

    private void wake(double r, double age, double show) { if (show <= .003) return; glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_COLOR); g.wake.use().set("uR", r).set("uAge", age).set("uShow", show).set("uHalf", hx, hy).set("uAt", 0, 0).set("uReach", 212); glBindVertexArray(blank); glDrawArrays(GL_TRIANGLES, 0, 6); glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA); }

    private void meteor(double t0, double length, double turn, double y, double x0, double x1, double show) {
        double t = (s - t0) / length; if (t <= 0 || t >= 1 || show <= 0) return; double a = (minute * 137 + turn) * Astro.RAD, cx = x0 + (x1 - x0) * t + 85 - 225, cy = 225 - y - 7; g.bind(0, "dial/meteor.png"); quad(g.pic.use().map("uMap", 0).set("uCut", 0, 0, 1, 1).set("uAlpha", show * Astro.clamp(5 * t, 0, 1) * Astro.clamp(4 * (1 - t), 0, 1)).set("uClip", RING), cx * Math.cos(a) + cy * Math.sin(a), cy * Math.cos(a) - cx * Math.sin(a), 85, 7, a);
    }

    /** Where the Earth stands on the first of every month. */
    private static final float[] MONTHS = new float[12];
    static { int[] first = {0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334}; for (int i = 0; i < 12; i++) MONTHS[i] = (float) Math.IEEEremainder(heading(2, 9861.5 + first[i]) * Astro.RAD, 2 * Math.PI); }

    /** A hair-thin line for each planet, the glow it leaves behind it, and a dot for the first of every month on the Earth's. */
    private void orbits() {
        double show = 1 - ss(.05, .42, op); if (show <= .003) return; float[] rad = new float[6], on = new float[6], spark = new float[6], seen = new float[6];
        for (int i = 0; i < 6; i++) { rad[i] = (float) (ORBIT[i] * zoom); on[i] = (float) Math.IEEEremainder(heading(i, m.days) * Astro.RAD, 2 * Math.PI); spark[i] = (float) Math.IEEEremainder(-sec * LAPS[i] / 10 * Astro.RAD, 2 * Math.PI); seen[i] = (float) show; }
        spot(g.orbit.use().floats("uRad", rad).floats("uOn", on).floats("uSpark", spark).floats("uShow", seen).set("uPx", 1 / g.scale).set("uLine", m.ambient ? .37 : 1).set("uTrail", m.ambient ? 0 : 1).floats("uMonth", MONTHS).set("uGleam", Math.IEEEremainder((s * 12 + 135 * m.leanX) * Astro.RAD, 2 * Math.PI)).set("uMid", flyX(0), flyY(0)).set("uLean", lx * zoom, ly * zoom), 0, 0, 184);
    }

    /** The planets, free in space in their true directions, and the belt of small rocks. When something steps forward the whole of it flies past. */
    private void orrery() {
        orbits(); if (far <= .003) return; double x = flyX(2.4 * lx), y = flyY(2.4 * ly);
        if (!m.ambient) { double b = .30 * (1 - ss(.06, .30, op)); whole("dial/belt_0.png", 250, -sec * .2, x, y, zoom, b, 1000); whole("dial/belt_1.png", 250, -sec * .3, x, y, zoom, b, 1000); }
        for (int i = 0; i < 6; i++) {
            double[] p = seat(i); double a = heading(i, m.days) * Astro.RAD, px = flyX(p[0]), py = flyY(p[1]), size = p[2] * zoom, show = far * (m.lift == i && m.taken > .998 ? 0 : 1); if (Math.hypot(px, py) > 240 + 2.4 * size) continue;
            if (!m.ambient) shadow(px + Math.sin(a) * size * .42, py + Math.cos(a) * size * .42, size * 1.10, .66 * show * (1 - ss(.2, .6, op))); globe(i, px, py, size, show * (m.ambient ? .51 : 1), a, m.ambient ? 0 : m.time);
            if (i == 2 && !(m.lift == MOON && m.taken > .998)) { double[] q = seat(MOON); sphere(flyX(q[0]), flyY(q[1]), Math.atan2(q[0], q[1]), m.lift == MOON ? liftR : q[2] * zoom, far * (m.ambient ? .5 : 1)); }
        }
    }

    private void sphere(double x, double y, double out, double size, double show) {
        double e = m.moon; double[] sun = Astro.unit(new double[]{Math.sin(e), .10, -Math.cos(e)}); double real = m.lift == MOON ? Finder.ease(op) : 0; double[] near = Astro.unit(new double[]{-Math.sin(out) * .8, -Math.cos(out) * .8, 1.25}); sun = Astro.unit(new double[]{sun[0] * real + near[0] * (1 - real), sun[1] * real + near[1] * (1 - real), sun[2] * real + near[2] * (1 - real)});      // small and lit by the dial's own Sun; true to tonight's phase as it comes forward
        g.bind(0, "moon_s.jpg"); g.bind(1, "ring.png");
        g.ball.use().map("uMap", 0).map("uRings", 1).set("uFine", 1).set("uR", size).set("uFlat", 0).set("uSpin", 0).set("uShow", show).set("uWide", 512).set("uMoon", 1).set("uRing", 0).set("uGain", 1.45).set("uRich", 0).set("uNight", .022).set("uSun", sun[0], sun[1], sun[2]).set("uAir", 0, 0, 0).rows("uAxes", new double[]{0, 0, 1, 1, 0, 0, 0, 1, 0}).many("uMates", 4, NONE); spot(g.ball, x, y, size * 1.08);
    }

    /** The gold minute track, the twelve figures of the zodiac as the stars draw them, and the date. */
    private void rim(double show) {
        if (show <= .003) return; if (m.ambient) { whole("dial/frame_aod.png", 450, 0, 0, 0, 1, show, 1000); return; }
        double light = (s * 12 + 135 * m.leanX) * Astro.RAD; g.bind(0, "dial/frame.png"); g.bind(1, "dial/frame_lit.png"); g.bind(2, "dial/wedge.png");
        quad(g.frame.use().map("uMap", 0).map("uLit", 1).map("uWedge", 2).set("uCut", 0, 0, 1, 1).set("uAlpha", show).set("uLod", Math.max(0, Math.log(2 / (g.scale * ring)) / Math.log(2))).set("uLight", Math.cos(light), -Math.sin(light)), 0, 0, 225 * ring, 225 * ring, 0);
        g.write(String.valueOf(dayOfMonth(m.local)), 0, -201, 20, 0, 0, 60, 0, .863f, .914f, 1f, show * (1 - ss(0, .3, op)));
    }

    private void globe(int i, double x, double y, double size, double show, double a, double time) {
        if (show <= .003) return; double lean = .8 * TILT[i] * Astro.RAD, el = (i == 5 ? 19 : 8) * Astro.RAD; double[] z = {Math.sin(lean) * Math.cos(el), Math.cos(lean) * Math.cos(el), Math.sin(el)}, e = Astro.unit(new double[]{-z[2] * z[0], -z[2] * z[1], 1 - z[2] * z[2]}), b = Astro.cross(z, e), sun = Astro.unit(new double[]{-Math.sin(a) * .80, -Math.cos(a) * .80, i == 5 ? 2.0 : 1.25});
        g.bind(0, WORLDS[i] + ".jpg"); g.bind(1, "ring.png");
        g.ball.use().map("uMap", 0).map("uRings", 1).set("uFine", 1).set("uR", size).set("uFlat", FLAT[i]).set("uSpin", 2.2 + SPIN[i] * time % (2 * Math.PI)).set("uShow", show).set("uWide", WIDE[i]).set("uMoon", 0).set("uRing", i == 5 ? 1 : 0).set("uGain", GAIN[i]).set("uRich", RICH[i]).set("uNight", NIGHT[i]).set("uSun", sun[0], sun[1], sun[2]).set("uAir", AIR[i][0], AIR[i][1], AIR[i][2]).rows("uAxes", new double[]{e[0], e[1], e[2], b[0], b[1], b[2], z[0], z[1], z[2]}).many("uMates", 4, NONE)
            .set("uHalf", hx, hy).set("uAt", x, y).set("uReach", size * (i == 5 ? 2.42 : 1.12)); glBindVertexArray(blank); glDrawArrays(GL_TRIANGLES, 0, 6);
    }

    private static final float[] NONE = new float[16];

    /** The always-on picture: dim, still, the galaxy's brightest clouds, the marks and the time. */
    void ambient(Now m, double hx, double hy, int blank) {
        moment(m, hx, hy, blank); glEnable(GL_BLEND); glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA); whole("dial/galaxy_aod.png", 440, (m.local % 86400000) / 240000.0, 0, 0, 1, 1, 1000); rim(1); orrery(); over();
    }

}
