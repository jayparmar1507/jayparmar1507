package com.akashganga.sky;

import static android.opengl.GLES30.*;

import java.io.IOException;
import java.text.NumberFormat;
import java.util.ArrayList;
import java.util.Calendar;
import java.util.List;
import java.util.Locale;
import java.util.TimeZone;

/** Draws one moment: the watch over its galaxy, or the live sky with what has come forward out of it, or the way from one to the other. */
final class Scene {
    final Catalog sky; final Finder finder; final Gfx gfx; final Stage stage = new Stage(); final Dial dial; private final Dial.Now now = new Dial.Now();
    /** Tilt of the wrist, -1 to 1; hours shown to 24 instead of 12; seconds since the screen lit up. */
    double[] lean = {0, 0}; boolean h24 = true; double woke = 9;
    private int stars, lines, blank, letters, starData, lineData, width = 450, height = 450; private double hx = 225, hy = 225, scale = 1, time;
    /** Year 2000 star frame to east, north, up, right now. */
    private double[] turned = {1, 0, 0, 0, 1, 0, 0, 0, 1}; private long utcNow, placed = Long.MIN_VALUE;
    boolean fine = true; private double pace = .016, slow; private int spared;
    /** Words of help, shown for a few seconds in place of the direction line. */
    private String help = "", helpMore = ""; private double helpLeft, helpShow;
    private Thing told, led; private double toldShow, ledShow, whereShow; private Catalog.Figure figure; private double figureShow, lineFocus; private int lineFigure = -1;

    Scene(Catalog sky, Finder finder, Gfx gfx, Catalog.Files files) throws IOException { this.sky = sky; this.finder = finder; this.gfx = gfx; dial = new Dial(gfx, files); }

    /** A second picture that uses what the first one has loaded. */
    Scene(Scene loaded, Finder finder) { sky = loaded.sky; gfx = loaded.gfx; dial = loaded.dial; this.finder = finder; }

    void begin() { first(); attach(); rest(); open(this); }

    /** Enough for the always-on picture of the dial, which is also the first thing seen. */
    void first() { gfx.first(); glFinish(); }

    /** Everything else that can be made on a second thread. */
    void rest() { gfx.rest(); starData = Gfx.buffer(sky.stars); lineData = Gfx.buffer(sky.lines); glFinish(); }

    /** The part that belongs to the thread that draws: for the first picture, and then for all others. */
    void attach() { glDisable(GL_DEPTH_TEST); glDisable(GL_CULL_FACE); int[] a = new int[1]; glGenVertexArrays(1, a, 0); blank = a[0]; }

    void open(Scene loaded) { starData = loaded.starData; lineData = loaded.lineData; letters = gfx.attach(); warming = true; frames = 0; stars = Gfx.array(starData, 28, 3, 0, 1, 12, 3, 16); lines = Gfx.array(lineData, 40, 3, 0, 3, 12, 4, 24); }

    /** The screen lights up with the watch on it. */
    void wake() { stage.wake(finder); woke = 0; pace = .016; slow = 0; if (!fine && spared++ < 3) fine = true; toldShow = ledShow = whereShow = helpShow = helpLeft = tags = hintShow = 0; told = led = null; }

    void size(int w, int h) { width = w; height = h; scale = Math.min(w, h) / 450.0; hx = w / scale / 2; hy = h / scale / 2; gfx.scale = scale; }

    void say(String a, String b, double seconds) { help = a; helpMore = b; helpLeft = seconds; }

    private void full(Gfx.Program p) { p.set("uHalf", hx, hy); glBindVertexArray(blank); glDrawArrays(GL_TRIANGLES, 0, 3); }

    private void spot(Gfx.Program p, double x, double y, double reach) { p.set("uHalf", hx, hy).set("uAt", x, y).set("uReach", reach); glBindVertexArray(blank); glDrawArrays(GL_TRIANGLES, 0, 6); }

    private static double toward(double v, double goal, double dt, double seconds) { double s = dt / seconds; return v < goal ? Math.min(goal, v + s) : Math.max(goal, v - s); }

    /** Where a direction lands on the screen: x, y, and how far in front it is. */
    static double[] place(double[] m, double[] v, double k) { double[] d = Astro.apply(m, v); double f = 2 / Math.max(1 + d[2], .05) * k; return new double[]{d[0] * f, d[1] * f, d[2]}; }

    /** Milliseconds on the clock on the wall. */
    static long wall(long utc) { return utc + TimeZone.getDefault().getOffset(utc); }

    /** True while something is on the move and every frame counts. */
    boolean busy() { return stage.state != Stage.WATCH || woke < 1.2 || warming || hintShow > .01; }

    private void refresh(long utc, double latitude, double longitude) { gfx.scale = scale; gfx.wordArray = letters; if (sky.by != this || Math.abs(utc - placed) > 1000) { sky.update(Astro.days(utc), latitude, longitude); placed = utc; sky.by = this; } }

    /** The always-on picture. */
    void ambient(long utc, long local, double latitude, double longitude) { refresh(utc, latitude, longitude); clear(); moment(utc, local); now.ambient = true; dial.ambient(now, hx, hy, blank); if (letters != 0) { gfx.write(String.valueOf(Dial.dayOfMonth(local)), 0, -171, 21, 0, 0, 60, 0, .34f, .37f, .42f, 1); gfx.flushWords(hx, hy); } glBindVertexArray(0); }

    /** The watch at any moment, standing still: its picture in the list of faces. */
    void still(long utc, long local, double latitude, double longitude, boolean dim) {
        if (dim) { ambient(utc, local, latitude, longitude); return; }
        refresh(utc, latitude, longitude); clear(); moment(utc, local); now.leanX = now.leanY = 0; now.wake = 9; now.arriving = false; now.here = 1; dial.prepare(local); dial.draw(now, hx, hy, blank); gfx.flushWords(hx, hy); glBindVertexArray(0);
    }

    private void clear() { glViewport(0, 0, width, height); glDisable(GL_BLEND); glClearColor(0, 0, 0, 1); glClear(GL_COLOR_BUFFER_BIT); }

    private void moment(long utc, long local) {
        now.ambient = false; now.local = local; now.days = utc / 86400000.0 - 10957.5; now.time = time; now.leanX = lean[0]; now.leanY = lean[1]; now.wake = woke; now.arriving = stage.state == Stage.ARRIVING; now.here = stage.state == Stage.WATCH ? 1 : stage.state == Stage.ARRIVING ? stage.step : 1 - stage.step;
        Thing sun = null, moon = null; for (Thing t : sky.things) { if (t.kind == Thing.SUN) sun = t; if (t.kind == Thing.MOON) moon = t; } double[] n = Astro.eclipticToEquator(new double[]{0, 0, 1}); now.moon = Math.atan2(Astro.dot(n, Astro.cross(sun.fixed, moon.fixed)), Astro.dot(sun.fixed, moon.fixed) - Astro.dot(sun.fixed, n) * Astro.dot(moon.fixed, n));      // how far the Moon has run ahead of the Sun
        double[] e = {moon.fixed[0], Astro.dot(moon.fixed, Astro.eclipticToEquator(new double[]{0, 1, 0}))}; now.moonSign = Math.atan2(e[1], e[0]) / Astro.RAD - Dial.NODE;      // measured from where the sign of Aries begins among the stars
        if (stage.state != was) { if (stage.state == Stage.LEAVING) { lifted = finder.focus != null; lift = seat(finder.focus); } else if (stage.state == Stage.ARRIVING && was != Stage.LEAVING) { lifted = finder.focus != null; lift = seat(finder.focus); } was = stage.state; }
        Thing f = stage.dial() ? finder.focus : null; now.lift = lift; now.lifted = lifted; if (f != null && lifted) now.grown = f.size; now.taken = f == null || !lifted ? 0 : Astro.smooth(.02, .14, finder.forward); now.pressed = pressed;
    }

    private int was = Stage.WATCH, lift = Dial.MIDDLE; private boolean lifted; private double pressed = 9;

    /** The place on the dial that something steps forward from. */
    private static int seat(Thing t) { return t == null ? Dial.MIDDLE : t.kind == Thing.MOON ? Dial.MOON : t.kind == Thing.PLANET && t.planet <= Astro.SATURN ? t.planet : Dial.MIDDLE; }

    /** The top button: the clock comes back. */
    void clock(double[] view) { if (stage.state != Stage.WATCH) pressed = 0; stage.clock(finder, new double[]{view[6], view[7], view[8]}); }

    void draw(double dt, long utc, double[] view, double hand, double latitude, double longitude) { draw(dt, utc, wall(utc), view, hand, latitude, longitude); }

    void draw(double dt, long utc, long local, double[] view, double hand, double latitude, double longitude) {
        time += dt; woke += dt; pressed += dt; if (stage.state != Stage.WATCH) watchPace(dt); double days = Astro.days(utc); utcNow = utc; turned = Astro.toWorld(days, latitude, longitude); double[] galaxy = Astro.times(Astro.TO_GALAXY, Astro.transposed(turned)); refresh(utc, latitude, longitude);
        dial.prepare(local); finder.dialTurn = dial.turn; stage.ready = !warming; stage.step(dt, finder, view, hand > 0); finder.open = stage.sky(); finder.step(dt, view, hand, galaxy); double p = finder.focus == null ? 0 : finder.forward, open = Finder.ease(finder.open); tags = toward(tags, stage.state == Stage.SKY && finder.focus == null || stage.state == Stage.LEAVING && finder.focus == null && stage.step > .5 ? 1 : 0, dt, .30);
        glViewport(0, 0, width, height); glDisable(GL_BLEND); moment(utc, local);
        if (stage.state == Stage.WATCH) { clear(); dial.draw(now, hx, hy, blank); hint(dt); if (warming && ++frames % 3 == 0) warm(); gfx.flushWords(hx, hy); glBindVertexArray(0); return; }
        double[] shown = finder.shown(view, galaxy), eq = Astro.times(shown, Astro.TO_GALAXY); boolean heart = finder.focus != null && finder.focus.kind == Thing.GALAXY;
        double k = 342.5 * (1 + (heart ? .55 : .10) * p + -.1788 * Finder.ease(finder.glide) * (1 - p)), bright = 1, still = Math.max(p, finder.glide), land = (1 - Astro.smooth(0, .45, still)) * tags;

        double wide = stage.dial() ? Dial.open(stage.state == Stage.ARRIVING, now.here) : 1; boolean closed = wide < .02; gain = bright * (.70 - .20 * p);      // while the watch still covers all of it, the sky need not be drawn
        if (closed) clear(); else { gfx.bind(0, "galaxy.jpg"); full(gfx.sky.use().map("uMap", 0).set("uK", k).set("uGain", gain).set("uFade", k > 420 ? 0 : k < 320 ? .6 : .25).set("uLand", land).rows("uGalaxy", shown).rows("uWorld", view)); }
        glEnable(GL_BLEND); glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_COLOR);
        lineFocus = toward(lineFocus, finder.near != null || figure != null ? 1 : 0, dt, .5); int want = finder.focus != null ? finder.focus.figure : finder.near != null && finder.near.figure >= 0 ? finder.near.figure : figure != null ? sky.figures.indexOf(figure) : -1; if (want != lineFigure && (lineFocus <= .01 || lineFigure < 0)) lineFigure = want; else if (want != lineFigure) { lineFocus = Math.max(0, lineFocus - dt * 5); if (lineFocus <= .01) lineFigure = want; }
        double thread = land * bright; if (!closed) { if (thread > .01) { gfx.line.use().rows("uSky", eq).set("uHalf", hx, hy).set("uK", k).set("uFigure", lineFigure).set("uLow", .17 * thread).set("uHigh", (.17 + .50 * lineFocus) * thread); glBindVertexArray(lines); glDrawArrays(GL_TRIANGLES, 0, sky.segments * 6); }
        gfx.star.use().rows("uSky", eq).set("uHalf", hx, hy).set("uK", k).set("uS", scale).set("uGain", 1.30 * bright).set("uDim", 1 - .22 * p).set("uTime", time).set("uLimit", fine ? 20 : 7.4); glBindVertexArray(stars); glDrawArrays(GL_POINTS, 0, sky.all);
        for (Thing t : sky.things) if (t.kind != Thing.STAR && t.kind != Thing.GALAXY && t != finder.focus) far(t, place(eq, t.fixed, k), 1 - .55 * p); }

        glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA);
        double low = Math.asin(Astro.clamp(view[8], -1, 1)) / Astro.RAD - 37; if (!closed && low < 15 && land > .01) { gfx.bind(0, "land.png"); full(gfx.land.use().map("uMap", 0).set("uK", k).set("uShow", land * bright).rows("uWorld", view)); compass(view, k, land * bright); }
        words(dt, view, eq, k, p, open);
        if (stage.dial()) dial.under(now, hx, hy, blank);
        if (finder.focus != null) object(finder.focus, place(eq, finder.focus.fixed, k), p, view, k, shown, days);
        ring(dt, eq, k, open);
        if (warming && ++frames % 3 == 0) warm();
        if (stage.dial()) dial.over();
        full(gfx.dress.use().set("uArrow", finder.arrow).set("uArrowShow", finder.arrowShow * open).set("uTime", time).set("uGuard", stage.dial() ? 219.5 - 5 * Astro.smooth(0, .10, wide) : 214).set("uVeil", Astro.smooth(.02, .48, wide)));      // what flies past fades to black before the bezel
        clock(local, stage.state == Stage.SKY ? 1 : stage.state == Stage.LEAVING ? Astro.smooth(.45, .95, stage.step) : 1 - Astro.smooth(0, .24, stage.step));
        gfx.flushWords(hx, hy); glBindVertexArray(0);
    }

    private double hintShow, tags; private double[] seen = {0, 0, 24.5};

    /** While the watch is showing: a fine gold ring closes round what is being found, in its own place on the dial; round the Sun if it is a star. */
    private void hint(double dt) {
        hintShow = toward(hintShow, finder.near != null && finder.settled > .08 ? 1 : 0, dt, .25); if (finder.near != null) { seen = dial.seat(seat(finder.near)); seen[2] = Math.max(seen[2] * (finder.near.planet == Astro.SATURN ? 2.4 : 1.35) + 4, 17) + (1 - Finder.ease(hintShow)) * 26; } if (hintShow > .01) spot(gfx.aim.use().set("uSize", seen[2]).set("uFill", Astro.clamp(finder.settled, 0, 1)).set("uShow", Finder.ease(hintShow)), seen[0], seen[1], seen[2] + 24);
    }

    /** The small time that stands in for the watch while a star is there. */
    private void clock(long local, double show) {
        if (show < .01) return; long h = local / 3600000 % 24, m = local / 60000 % 60; if (!h24) h = h % 12 == 0 ? 12 : h % 12; double a = Finder.ease(show); gfx.write(h + ":" + (m < 10 ? "0" : "") + m, 0, -194 - 5 * (1 - a), 24, 0, .04, 90, 0, .86f, .92f, 1f, a);
    }

    private boolean warming = true; private int frames;

    /** During the opening: loads pictures and runs each heavy program once on a single unseen point, so its first real use is instant. */
    private void warm() {
        if (frames == 6) { gfx.bind(0, "galaxy.jpg"); double[] one = {1, 0, 0, 0, 1, 0, 0, 0, 1}; spot(gfx.hole.use().map("uMap", 0).set("uR", 10).set("uShow", 0).set("uK", 342).set("uGain", 1).rows("uGalaxy", one), 0, 224, .6); spot(gfx.sun.use().set("uR", 10).set("uShow", 0).many("uHue", 3, hues(1)), 0, 224, .6); }
        else if (frames == 9) { gfx.bind(0, "galaxy.jpg"); gfx.bind(1, "ring.png"); spot(gfx.ball.use().map("uMap", 0).map("uRings", 1).set("uR", 10).set("uWide", 512).set("uShow", 0).rows("uAxes", new double[]{1, 0, 0, 0, 1, 0, 0, 0, 1}), 0, 224, .6); }
        else warming = gfx.warm() || frames < 12;
    }

    /** If the chip cannot keep up, the finest dust and the smallest ripples are left out, so movement stays smooth. */
    private void watchPace(double dt) { pace += (Math.min(dt, .1) - pace) * .03; slow = pace > .027 ? slow + dt : 0; if (slow > 1.5) fine = false; }

    /** Sun, Moon and planets while they are still far off: small discs of light in their true places. */
    private void far(Thing t, double[] at, double show) {
        if (at[2] < .3 || Math.hypot(at[0], at[1]) > 260) return;
        float[] c = tint(t); double s = t.kind == Thing.SUN ? 34 : t.kind == Thing.MOON ? 22 : Astro.clamp(12 - 1.5 * t.magnitude, 5, 17); spot(gfx.glow.use().set("uTint", c[0] * show, c[1] * show, c[2] * show).set("uSize", s), at[0], at[1], s * 3);
    }

    private static float[] tint(Thing t) {
        if (t.kind == Thing.MOON) return new float[]{.92f, .95f, 1f}; if (t.kind == Thing.SUN) return new float[]{1f, .84f, .52f};
        float[][] p = {{.86f, .80f, .74f}, {1f, .95f, .82f}, null, {1f, .56f, .34f}, {1f, .90f, .74f}, {1f, .85f, .58f}, {.60f, .92f, .96f}, {.45f, .62f, 1f}};
        if (t.kind == Thing.PLANET) return p[t.planet]; double b = t.colour; return b < 0 ? new float[]{.74f, .85f, 1f} : b < .5 ? new float[]{.92f, .95f, 1f} : b < 1 ? new float[]{1f, .90f, .70f} : b < 1.35 ? new float[]{1f, .78f, .50f} : new float[]{1f, .60f, .34f};
    }

    private void compass(double[] view, double k, double show) {
        String[] n = {"N", "NE", "E", "SE", "S", "SW", "W", "NW"};
        for (int i = 0; i < 8; i++) {
            double a = i * Math.PI / 4; double[] at = place(view, new double[]{Math.sin(a) * .9973, Math.cos(a) * .9973, -.0732}, k), up = place(view, new double[]{Math.sin(a) * .9998, Math.cos(a) * .9998, .0175}, k); double r = Math.hypot(at[0], at[1]); if (at[2] < .3 || r > 190) continue;
            boolean main = i % 2 == 0; float g = i == 0 ? 1 : 0; gfx.write(n[i], at[0], at[1], main ? 30 : 19, 0, .04, 90, Math.atan2(-(up[0] - at[0]), up[1] - at[1]), .84f + .16f * g, .91f - .11f * g, 1 - .48f * g, show * (main ? .92 : .6) * (1 - Astro.smooth(150, 188, r)));
        }
    }

    private void ring(double dt, double[] eq, double k, double open) {
        Thing t = finder.near; double p = finder.focus == null ? 0 : finder.forward; double show = Math.max(tags, finder.anchor == 0 && !finder.leaving && finder.focus != null ? 1 : 0) * (1 - Astro.smooth(.05, .55, p)); if (show < .01) return;
        double x = 0, y = 0, s = 25; if (t != null) { double[] at = place(eq, t.fixed, k); double w = Finder.ease(finder.ring); x = at[0] * w; y = at[1] * w; if (finder.focus != null) { x = at[0] * finder.anchor; y = at[1] * finder.anchor; } s = 25 - 6 * w + 95 * Finder.ease(p); }
        spot(gfx.aim.use().set("uSize", s).set("uFill", finder.focus != null ? 1 : Astro.clamp(finder.settled, 0, 1)).set("uShow", show * (t == null ? .55 : 1)), x, y, s + 22);
        if (finder.guide != null && finder.guide != t && finder.focus == null) { double[] g = place(eq, finder.guide.fixed, k); if (g[2] > .3 && Math.hypot(g[0], g[1]) < 200) spot(gfx.aim.use().set("uSize", 17 + 3 * Math.sin(time * 5)).set("uFill", 1).set("uShow", open), g[0], g[1], 44);
            double far = Math.hypot(g[0], g[1]); if (g[2] > .3 && far < 230 && far > 50) {                       // a trail of light from it to the middle: bring it here
                glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_COLOR); int n = (int) (far / 21); for (int i = 0; i < n; i++) { double u = (i + time * 1.6 % 1) / n, z = 1 - u, d = Math.sin(Math.PI * Math.min(1, u * 1.02)) * open; double f = 1 - (28 + (far - 52) * z) / far; spot(gfx.glow.use().set("uTint", d, .80 * d, .48 * d).set("uSize", 5.5 + 2.5 * u), g[0] * (1 - f), g[1] * (1 - f), 24); } glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA); } }
    }

    private static final float[][] AMBER = {{.14f, .015f, .003f}, {.86f, .185f, .024f}, {2.2f, .82f, .155f}, {4.4f, 3.2f, 1.55f}}, GOLD = {{.20f, .055f, .008f}, {1.0f, .42f, .075f}, {2.3f, 1.42f, .42f}, {4.5f, 3.9f, 2.6f}}, WHITE = {{.10f, .15f, .29f}, {.62f, .80f, 1.20f}, {1.8f, 2.05f, 2.55f}, {4.6f, 4.7f, 4.9f}}, BLUE = {{.012f, .045f, .22f}, {.20f, .46f, 1.25f}, {1.30f, 1.85f, 2.95f}, {4.5f, 4.75f, 5.2f}};
    private static final double[] AT = {-.22, .10, .68, 1.45}; private static final float[][][] HUES = {BLUE, WHITE, GOLD, AMBER};

    private static float[] hues(double b) {
        int i = b < AT[1] ? 0 : b < AT[2] ? 1 : 2; double f = Astro.clamp((b - AT[i]) / (AT[i + 1] - AT[i]), 0, 1); float[] o = new float[12];
        for (int k = 0; k < 12; k++) o[k] = (float) (HUES[i][k / 3][k % 3] * (1 - f) + HUES[i + 1][k / 3][k % 3] * f); return o;
    }

    static final double UP = 38; private double gain;

    private void object(Thing t, double[] from, double p, double[] view, double k, double[] shown, double days) {
        // while it starts to move it still sits at its true place, then it glides to the middle
        double w = Astro.smooth(.02, .75, p), n = finder.anchor * (1 - w), x = from[2] > .2 ? from[0] * n : 0, y = (from[2] > .2 ? from[1] * n : 0) + UP * w, size = t.size * (.05 + .95 * Math.pow(p, 1.2)); if (stage.dial() && lifted) { x = dial.liftX; y = dial.liftY; size = dial.liftR; } double show = Astro.smooth(.02, .14, p); float[] c = tint(t); boolean jewel = stage.dial() && lifted && lift != Dial.MIDDLE; double early = jewel ? 0 : 1 - Astro.smooth(0, .22, p);      // a jewel of the dial needs no light to show where it is
        glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_COLOR); spot(gfx.glow.use().set("uTint", c[0], c[1], c[2]).set("uSize", 9 + 30 * p).set("uTint", c[0] * early, c[1] * early, c[2] * early), x, y, 3 * (9 + 30 * p));
        if (p < .02) { glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA); return; }
        double halo = t.kind == Thing.STAR || t.kind == Thing.SUN || t.kind == Thing.GALAXY ? 0 : .16; if (halo > 0) spot(gfx.glow.use().set("uTint", c[0] * halo * show, c[1] * halo * show, c[2] * halo * show).set("uSize", size * 1.9), x, y, size * 5.7);
        glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA);
        if (t.kind == Thing.GALAXY) { gfx.bind(0, "galaxy.jpg"); double r = Math.min(size * 4.6, 175); spot(gfx.hole.use().map("uMap", 0).set("uR", size).set("uTime", time).set("uShow", show).set("uK", k).set("uGain", gain).set("uFine", fine ? 1 : 0).rows("uGalaxy", shown), x, y, r); return; }
        if (t.kind != Thing.PLANET && t.kind != Thing.MOON) { spot(gfx.sun.use().set("uR", size).set("uTime", time * .9 + 20).set("uShow", show).set("uCool", Astro.smooth(.55, 1.1, t.colour)).set("uFine", fine ? 1 : 0).many("uHue", 3, hues(t.colour)), x, y, size * 2.6); return; }
        globe(t, x, y, size, show, view, days);
    }

    // poles in the sky (right ascension and declination), flattening, turns shown per second, picture width, brightness
    private static final double[][] BODY = {{281.0, 61.4, 0, .02, 512, 1.75}, {272.8, 67.2, 0, -.03, 512, 1.25}, null, {317.7, 52.9, .006, .05, 1024, 1.75}, {268.06, 64.50, .065, .10, 1536, 1.55}, {40.59, 83.54, .098, .10, 1024, 1.60}, {257.3, -15.2, .023, .05, 256, 1.35}, {299.4, 42.95, .017, .05, 512, 1.6}};
    private static final double[][] AIR = {{0, 0, 0}, {.30, .24, .13}, null, {.10, .055, .04}, {.03, .025, .02}, {.03, .025, .015}, {.05, .16, .18}, {.03, .09, .26}};

    private void globe(Thing t, double x, double y, double size, double show, double[] view, double days) {
        double[] back = {-t.fixed[0], -t.fixed[1], -t.fixed[2]};
        double[] up = up(t, view), right = Astro.cross(up, back); boolean moon = t.kind == Thing.MOON;                 // the picture is upright the way the sky is upright on the watch now
        double[] pole = moon ? Astro.eclipticToEquator(new double[]{0, 0, 1}) : pole(BODY[t.planet][0], BODY[t.planet][1]);
        double[] z = {Astro.dot(pole, right), Astro.dot(pole, up), Astro.dot(pole, back)}; if (moon) { z[2] = 0; z = Astro.unit(z); } else { double tilt = Math.atan2(z[0], z[1]), flat = Math.hypot(z[0], z[1]); tilt = .5 * Math.sin(tilt); z = new double[]{flat * Math.sin(tilt), flat * Math.cos(tilt), z[2]}; }   // planets lean the true way, but never lie on their side
        if (t.planet == Astro.SATURN) { double open = Math.max(Math.abs(z[2]), .20) * (z[2] < 0 ? -1 : 1), s = Math.sqrt((1 - open * open) / Math.max(1e-6, z[0] * z[0] + z[1] * z[1])); z = new double[]{z[0] * s, z[1] * s, open}; }   // rings never quite edge-on, so they can be seen
        double[] a = Astro.unit(new double[]{-z[2] * z[0], -z[2] * z[1], 1 - z[2] * z[2]}), b = Astro.cross(z, a); double[] axes = {a[0], a[1], a[2], b[0], b[1], b[2], z[0], z[1], z[2]};
        double[] sun = {Astro.dot(t.light, right), Astro.dot(t.light, up), Astro.dot(t.light, back)}; if (t.planet >= Astro.MARS) { double side = sun[0] < 0 ? -1 : 1; sun = Astro.unit(new double[]{sun[0] + side * .42, sun[1] + .14, sun[2] + .02}); }
        if (t.planet == Astro.SATURN) { double l = Astro.dot(sun, z), w = z[2] < 0 ? -.36 : .36; sun = Astro.unit(new double[]{sun[0] + (w - l) * z[0], sun[1] + (w - l) * z[1], sun[2] + (w - l) * z[2]}); }   // and lit from above, so they cast their shadow on the globe
        if (moon && lifted && stage.dial()) { double lean = Math.atan2(z[0], z[1]) * (1 - Astro.smooth(.10, .92, finder.forward)), c = Math.cos(lean), s = Math.sin(lean); for (double[] v : new double[][]{a, b, z, sun}) { double q = v[0] * c - v[1] * s; v[1] = v[0] * s + v[1] * c; v[0] = q; } axes = new double[]{a[0], a[1], a[2], b[0], b[1], b[2], z[0], z[1], z[2]}; }      // from upright, as on the dial, to the way it really hangs in the sky
        gfx.bind(0, t.picture + ".jpg"); gfx.bind(1, "ring.png"); double[] q = moon ? new double[]{0, 0, 0, 0, 1536, 1.30} : BODY[t.planet], air = moon ? AIR[0] : AIR[t.planet]; float[] mates = new float[16];
        if (t.planet == Astro.JUPITER) { double[] m = mates(days); for (int i = 0; i < 4; i++) { double r = MATE[i][0], u = m[i]; double[] v = Astro.apply(Astro.transposed(axes), new double[]{r * Math.cos(u), r * Math.sin(u), 0}); mates[4 * i] = (float) v[0]; mates[4 * i + 1] = (float) v[1]; mates[4 * i + 2] = (float) v[2]; mates[4 * i + 3] = (float) MATE[i][1]; } }
        double reach = t.planet == Astro.SATURN ? 2.42 : t.planet == Astro.JUPITER ? 2.75 : 1.06;
        spot(gfx.ball.use().map("uMap", 0).map("uRings", 1).set("uFine", fine ? 1 : 0).set("uR", size).set("uFlat", q[2]).set("uSpin", moon ? 0 : q[3] * finder.sinceLock + (t.planet == Astro.JUPITER ? 4.1 : 1.2)).set("uShow", show).set("uWide", q[4]).set("uMoon", moon ? 1 : 0).set("uRing", t.planet == Astro.SATURN ? 1 : 0).set("uGain", q[5]).set("uRich", 0).set("uNight", moon ? .035 : t.planet < 2 ? .030 : .006).set("uSun", sun[0], sun[1], sun[2]).set("uAir", air[0], air[1], air[2]).rows("uAxes", axes).many("uMates", 4, mates).many("uMateHue", 3, MATE_HUE), x, y, size * reach);
    }

    /** The watch's own "up", carried into the star frame and squared to the direction of the object. */
    private double[] up(Thing t, double[] view) {
        double[] u = {view[3], view[4], view[5]}; double d = Astro.dot(u, t.now); u = Astro.unit(new double[]{u[0] - d * t.now[0], u[1] - d * t.now[1], u[2] - d * t.now[2]});
        return Astro.apply(Astro.transposed(turned), u);
    }

    private static double[] pole(double a, double d) { a *= Astro.RAD; d *= Astro.RAD; return new double[]{Math.cos(d) * Math.cos(a), Math.cos(d) * Math.sin(a), Math.sin(d)}; }

    // Io, Europa, Ganymede, Callisto: distance and size drawn (drawn closer than they are, in their true order and at their true angles)
    private static final double[][] MATE = {{1.42, .050}, {1.78, .044}, {2.18, .064}, {2.62, .058}};
    private static final float[] MATE_HUE = {1.0f, .82f, .42f, .92f, .88f, .80f, .72f, .66f, .58f, .50f, .46f, .42f};

    /** Angles of Jupiter's four big moons, measured from the side facing the Earth. */
    static double[] mates(double d) {
        double r = Astro.RAD, V = (172.74 + .00111588 * d) * r, M = (357.529 + .9856003 * d) * r, sv = .329 * Math.sin(V), N = (20.020 + .0830853 * d + sv) * r, J = 66.115 + .9025179 * d - sv, A = 1.915 * Math.sin(M) + .020 * Math.sin(2 * M), B = 5.555 * Math.sin(N) + .168 * Math.sin(2 * N), K = (J + A - B) * r;
        double e = 1.00014 - .01671 * Math.cos(M) - .00014 * Math.cos(2 * M), j = 5.20872 - .25208 * Math.cos(N) - .00611 * Math.cos(2 * N), D = Math.sqrt(j * j + e * e - 2 * j * e * Math.cos(K)), psi = Math.asin(e / D * Math.sin(K)) / r, t = d - D / 173;
        double[] a = {163.8069, 358.4140, 5.7176, 224.8092}, w = {203.4058646, 101.2916335, 50.2345180, 21.4879800}, u = new double[4]; for (int i = 0; i < 4; i++) u[i] = Math.IEEEremainder(a[i] + w[i] * t + psi - B, 360) * r; return u;
    }

    private static final NumberFormat COUNT = NumberFormat.getIntegerInstance(Locale.ENGLISH);

    private static String cap(String s) { return s.length() == 0 ? s : s.substring(0, 1).toUpperCase(Locale.ENGLISH) + s.substring(1); }

    /** Two short lines about what has come forward. The second one changes every few seconds. */
    String[] about(Thing t, long utc, double since) {
        boolean other = since % 9 > 4.8; Calendar c = Calendar.getInstance(); c.setTimeInMillis(utc); int year = c.get(Calendar.YEAR); String who = t.indian.length() > 0 ? t.indian : "";
        if (t.kind == Thing.MOON) { int lit = (int) Math.round(Catalog.lit(t) * 100); return new String[]{who + "  ·  " + lit + "% lit", COUNT.format(Math.round(t.distance / 100) * 100) + " km away"}; }
        if (t.kind == Thing.SUN) return new String[]{who + "  ·  our own star", other ? "8 light-minutes away" : "Never look straight at it"};
        if (t.kind == Thing.GALAXY) return new String[]{who, other ? "4 million Suns, one black hole" : "26,700 light-years away"};
        if (t.kind == Thing.PLANET) { long m = Math.round(t.distance * 8.3167); return new String[]{who, other ? COUNT.format(Math.round(t.distance * 149.597870)) + " million km" : m >= 100 ? "Its light took " + m / 60 + " h " + m % 60 + " min" : "Its light took " + m + " min"}; }
        String kind = who.length() > 0 ? who + "  ·  " + t.about.toLowerCase(Locale.ENGLISH) : cap(t.about.toLowerCase(Locale.ENGLISH)); double y = t.lightYears; String far = (y == Math.rint(y) ? COUNT.format((long) y) : String.valueOf(y)) + " light-years away";
        if (y <= 0) return new String[]{kind, "In " + t.home}; double left = year - y; String born = y < 100 ? "This light left in " + Math.round(left) : left > 0 ? "Light from around " + Math.round(left / 10) * 10 : "Light older than history"; return new String[]{kind, other ? born : far};
    }

    private String[] aboutNow = {"", ""}, aboutOld = {"", ""}; private double aboutShow = 1;

    private void words(double dt, double[] view, double[] eq, double k, double p, double open) {
        Thing f = finder.focus; if (f != null && !finder.leaving && toldShow <= .01 && told != f) { told = f; aboutNow = about(f, utcNow, 0); aboutShow = 1; } boolean telling = f != null && told == f && !finder.leaving && p > .45; toldShow = toward(toldShow, telling ? 1 : 0, dt, telling ? .55 : .28);
        Thing g = finder.guide; if (g != led && ledShow <= .01) led = g; ledShow = toward(ledShow, g != null && g == led && f == null ? 1 : 0, dt, .25);
        if (helpLeft > 0) helpLeft -= dt; boolean helping = helpLeft > 0 && f == null && g == null; helpShow = toward(helpShow, helping ? 1 : 0, dt, .4);
        boolean free = f == null && g == null && !helping && stage.state == Stage.SKY; whereShow = toward(whereShow, free && toldShow < .01 && ledShow < .01 && helpShow < .01 ? 1 : 0, dt, .3);
        double dark = Math.max(toldShow, Math.max(ledShow, Math.max(helpShow, whereShow * .75))) * open; if (dark > .01) full(gfx.shade.use().set("uShow", dark));
        if (toldShow > .01 && told != null) {
            String[] n = about(told, utcNow, finder.sinceLock); if (!n[1].equals(aboutNow[1])) { aboutShow = toward(aboutShow, 0, dt, .3); if (aboutShow <= 0) aboutNow = n; } else aboutShow = toward(aboutShow, 1, dt, .3);
            double a = Finder.ease(toldShow), rise = 7 * (1 - a); gfx.write(told.name.toUpperCase(Locale.ENGLISH), 0, -101 - rise, 34, 0, .13, 290, 0, .93f, .96f, 1f, a); gfx.write(n[0], 0, -128 - rise, 22, 1, .01, 276, 0, .68f, .81f, 1f, a); gfx.write(aboutNow[1], 0, -154 - rise, 22, 1, .01, 236, 0, 1f, .82f, .53f, a * aboutShow);
        }
        if (ledShow > .01 && led != null) { double a = Finder.ease(ledShow); gfx.write(led.name.toUpperCase(Locale.ENGLISH), 0, -101, 31, 0, .13, 290, 0, .93f, .96f, 1f, a); String in = led.kind == Thing.GALAXY ? "Heart of Akash Ganga" : led.indian; gfx.write(in, 0, -127, 21, 1, .01, 280, 0, .68f, .81f, 1f, a); gfx.write(Finder.where(led.now), 0, -153, 22, 1, .01, 240, 0, 1f, .82f, .53f, a); }
        if (helpShow > .01) { double a = Finder.ease(helpShow); gfx.write(help, 0, -114, 25, 0, .01, 300, 0, .93f, .96f, 1f, a); gfx.write(helpMore, 0, -142, 21, 1, .01, 264, 0, 1f, .82f, .53f, a); }
        // which figure of the sky the watch is looking at, and in what direction
        Catalog.Figure best = null; double least = 17; double[] ahead = Astro.apply(Astro.transposed(turned), new double[]{view[6], view[7], view[8]}); for (int i = 0; i < sky.figures.size(); i++) { Catalog.Figure c = sky.figures.get(i); double d = Finder.apart(ahead, c.middle) - (c == figure ? 2 : 0); if (d < least) { least = d; best = c; } }
        if (best != figure) { figureShow = toward(figureShow, 0, dt, .25); if (figureShow <= 0) figure = best; } else figureShow = toward(figureShow, 1, dt, .25);
        if (whereShow > .01) { double a = Finder.ease(whereShow); if (figure != null) gfx.write(figure.name + (figure.indian.length() > 0 ? "  ·  " + figure.indian : ""), 0, -122, 25, 0, .02, 290, 0, .86f, .92f, 1f, a * figureShow); gfx.write(Finder.where(new double[]{view[6], view[7], view[8]}), 0, -149, 21, 1, .01, 244, 0, 1f, .82f, .53f, a * .92); }
        // names beside the few brightest things in view
        double names = tags * (1 - Astro.smooth(0, .3, p)); if (names > .01) { List<double[]> taken = new ArrayList<double[]>(); for (int i = sky.things.size() - 1, k0 = 0; k0 < sky.things.size(); k0++, i--) { Thing t = sky.things.get(k0 < 9 ? i : k0 - 9); if (t.kind == Thing.STAR && t.magnitude > 1.45 || t.now[2] < .03 || t.planet > 5 || t == finder.guide || t == finder.near) continue; double[] at = place(eq, t.fixed, k); double r = Math.hypot(at[0], at[1]); if (at[2] < .4 || r > 172 || at[1] < -50) continue; String s = t.kind == Thing.GALAXY ? "Heart of the galaxy" : t.name; double half = gfx.width(s, 18, 1, .03f) / 2 + 4, y = at[1] - 31; if (!free(taken, at[0], y, half)) { y = at[1] + 20; if (!free(taken, at[0], y, half)) continue; } taken.add(new double[]{at[0], y, half}); taken.add(new double[]{at[0], at[1] - 6, 9}); gfx.write(s, at[0], y, 18, 1, .03, 150, 0, .80f, .88f, 1f, names * .85 * (1 - Astro.smooth(135, 170, r))); } }
    }

    /** Whether a name fits here without touching another one. */
    private static boolean free(List<double[]> taken, double x, double y, double half) { for (double[] t : taken) if (Math.abs(t[0] - x) < t[2] + half && Math.abs(t[1] - y) < 19) return false; return true; }

}
