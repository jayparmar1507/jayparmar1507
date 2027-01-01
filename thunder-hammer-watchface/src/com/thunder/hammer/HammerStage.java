package com.thunder.hammer;

import static android.opengl.GLES30.*;

/** Draws the face: the living night with the hammer in the sand, the hands, and after a touch the film. */
final class HammerStage implements Stage {
    /** The moments of the film, in seconds of its own clock: the touch, the hammer leaves the sand, the last flash, the hands come back, the film is over. */
    static final double TAP = 3.6, OUT = 4.55, END = 13.6, BACK = END + .45, LAST = 14.95, DONE = BACK + 2.2, LEAVE = TAP + .02;
    /** Pictures of the film for each second, and the number that the first one in the file had. */
    static final int RATE = 48, FIRST = 173;
    private static final double[] BOLTS = {10.75, .16};
    private final HammerKit kit; private final int[] shot = new int[3]; private final float[] angles = new float[3], to = new float[64], from = new float[64], longs = new float[12]; private int w, h, none, sand, turn; private float point = 1 / 225f; private Film film; private boolean filled, playing; /** Seconds on the film's clock while it runs. */ private double t;
    private double time, up = 9, strike = 9, strong;
    private boolean to24 = true;

    HammerStage(HammerKit kit) { this.kit = kit; for (int k = 0; k < 3; k++) for (int i = 0; i < 4; i++) longs[4 * k + i] = HammerKit.HAND[k][i]; }

    @Override public void attach() {
        none = Gfx.nothing(); int[] a = new int[1]; glGenVertexArrays(1, a, 0); sand = a[0]; glBindVertexArray(sand); glBindBuffer(GL_ARRAY_BUFFER, kit.grains); int[] n = {3, 2, 4}, at = {0, 12, 20}; for (int i = 0; i < 3; i++) { glEnableVertexAttribArray(i); glVertexAttribPointer(i, n[i], GL_FLOAT, false, HammerKit.ROW, at[i]); } glBindVertexArray(0); glBindBuffer(GL_ARRAY_BUFFER, 0);
    }

    @Override public void size(int w, int h) { this.w = w; this.h = h; point = 2f / Math.min(w, h); }

    private static double soft(double a, double b, double x) { double q = Math.min(Math.max((x - a) / (b - a), 0), 1); return q * q * (3 - 2 * q); }

    private static double pulse(double x, double from, double fades) { double q = x - from; return q < 0 ? 0 : Math.min(1, q / .025 + .2) * Math.exp(-q / fades); }

    /** A number between nought and one that always belongs to k. */
    private static double chance(long k) { k = (k ^ 0x5DEECE66DL) * 0x5851F42D4C957F2DL + 0x14057B7EF767814FL; k ^= k >>> 29; k *= 0xBF58476D1CE4E5B9L; k ^= k >>> 32; return (k >>> 11) / (double) (1L << 53); }

    /** Lightning far away, now on one side and now on the other, every eight seconds or so. side: 0 left, 1 right. */
    private double far(int side) {
        double s = 0; long k = (long) Math.floor(time / 8.5); if (time > 2.5) for (long i = k - 1; i <= k; i++) { if (i < 0) continue; double at = i * 8.5 + 1.5 + 5.5 * chance(3 * i), big = .45 + .5 * chance(3 * i + 1); boolean right = chance(3 * i + 2) < .5; double v = big * (pulse(time, at, .07) + .55 * pulse(time, at + .15, .05) + .85 * pulse(time, at + .31, .20)); s += right == (side == 1) ? v : v * .22; }
        return Math.min(1, s + (side == 0 ? .95 : .55) * (pulse(up, .03, .07) * .8 + pulse(up, .17, .26)) + strong * (side == 0 ? .8 : 1) * (pulse(strike, 0, .08) + .8 * pulse(strike, .16, .25)));
    }

    // ---- what happens

    @Override public void clock(boolean to24) { this.to24 = to24; }

    @Override public void wake() { up = 0; time = 0; strike = 9; stop(); if (film == null) film = new Film(kit.files, "film.bin"); }

    private void stop() { if (playing && film != null) film.jump(0); playing = false; filled = false; }

    @Override public void rest() { stop(); }

    @Override public void close() { stop(); if (film != null) { film.close(); film = null; } }

    @Override public boolean busy() { return playing || up < 1.4 || strike < .8; }

    @Override public boolean whole() { return !playing || t > DONE - .3; }

    @Override public void touch(double x, double y) {
        if (film == null || film.why() != null) { strike = 0; strong = 1; return; }      // without the film there is still a flash
        if (!playing) { playing = true; filled = false; t = TAP; } else if (t < END - .5 && t > TAP + .8) { t = END - .24; film.jump(number()); }      // a second touch goes straight to the last flash
    }

    /** The picture of the film that belongs to this moment. */
    private int number() { return Math.min(Math.max((int) Math.floor(t * RATE + .5), FIRST), (int) (LAST * RATE)) - FIRST; }

    // ---- drawing

    private void begin() { glBindFramebuffer(GL_FRAMEBUFFER, 0); glViewport(0, 0, w, h); glDisable(GL_BLEND); glDisable(GL_SCISSOR_TEST); glDisable(GL_DEPTH_TEST); glDisable(GL_CULL_FACE); glBindVertexArray(none); glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA); glClearColor(0, 0, 0, 1); glClear(GL_COLOR_BUFFER_BIT); }      // wiping spares many chips the fetching of the old picture, and a chip that draws nothing is found out

    private void quad() { glDrawArrays(GL_TRIANGLE_STRIP, 0, 4); }

    private void night(double left, double right, double rune, double x, double y, double light) {
        Gfx.Program p = kit.night.use().map("uBase", 0, kit.map[HammerKit.BASE]).map("uLeft", 1, kit.map[HammerKit.LEFT]).map("uRight", 2, kit.map[HammerKit.RIGHT]).map("uRune", 3, kit.map[HammerKit.RUNE]).map("uQuiet", 4, kit.map[HammerKit.QUIET]).map("uNoise", 5, kit.map[HammerKit.NOISE]);
        p.set("uShift", 0, 0).set("uTilt", x, y).set("uTime", time % 5700).set("uL", left).set("uR", right).set("uP", rune).set("uUp", light); quad();
    }

    /** turn: see Shaders.FRONT. */
    private void dial(long local, int turn, double way, double flash, double words) {
        glEnable(GL_BLEND); angles[0] = (float) Hands.hour(local); angles[1] = (float) Hands.minute(local); angles[2] = (float) Hands.second(local);
        if (turn != 3) {
            kit.marks.use().map("uMarks", 0, kit.map[HammerKit.MARKS]).map("uQuiet", 4, kit.map[HammerKit.QUIET]).whole("uTurn", turn).set("uWay", way).set("uFlash", flash).set("uShift", 0, 0); quad();
            Gfx.Program p = kit.hand.use().map("uQuiet", 4, kit.map[HammerKit.QUIET]).whole("uTurn", turn).set("uWay", way).set("uFlash", flash).set("uPoint", point).set("uShift", 0, 0);
            for (int k = 0; k < 3; k++) { place(p, k); p.set("uOff", .0075, .0125).whole("uKind", 3); quad(); p.set("uOff", 0, 0).whole("uKind", k == 2 ? 1 : 0); glUniform3f(p.of("uCore"), k == 0 ? .30f : .50f, k == 0 ? .47f : .77f, k == 0 ? .0028f : .0022f); quad(); } p.set("uLong", -.04, .04).set("uWide", .04, .04).whole("uKind", 2); quad();
        }
        if (words > .004) word(0, Hands.date(local), .62, .78, .85, .94, words * .92);
    }

    private void place(Gfx.Program p, int k) { float[] d = HammerKit.HAND[k]; p.set("uAngle", angles[k]).set("uLong", d[0], d[1]).set("uWide", d[2], d[3]); }

    /** The grains that hands and marks turn into. sign: 1 flying off, -1 coming home. */
    private void grains(int sign, double way, double rate, double red, double green, double blue) {
        Gfx.Program p = kit.dust.use().map("uQuiet", 4, kit.map[HammerKit.QUIET]).many("uLong", 4, longs).set("uWay", way).set("uRate", rate).set("uSign", sign).set("uSize", Math.min(w, h) / 450. * 4.6); glUniform3f(p.of("uAngles"), angles[0], angles[1], angles[2]); glUniform3f(p.of("uColour"), (float) red, (float) green, (float) blue); glBindVertexArray(sand); glDrawArrays(GL_POINTS, 0, HammerKit.GRAINS); glBindVertexArray(none);
    }

    /** One line of letters in the middle, sharp to the point of the glass. */
    private void word(int set, String s, double y, double red, double green, double blue, double on) {
        float n = Math.min(w, h) / 2f, z = n / 225, wide = 0; int k = 0; for (int i = 0; i < s.length(); i++) wide += kit.glyph[set][s.charAt(i)][6]; float x = -wide * z / 2;
        for (int i = 0; i < s.length() && k < 16; i++) { float[] g = kit.glyph[set][s.charAt(i)]; if (s.charAt(i) != ' ') { to[4 * k] = Math.round(x + n) / n - 1; to[4 * k + 1] = Math.round((float) y * n - g[5] * z / 2 + n) / n - 1; to[4 * k + 2] = g[4] * z / n; to[4 * k + 3] = g[5] * z / n; System.arraycopy(g, 0, from, 4 * k, 4); k++; } x += g[6] * z; }
        glEnable(GL_BLEND); Gfx.Program p = kit.words.use().map("uSheet", 0, kit.letters).many("uTo", 4, to).many("uFrom", 4, from).set("uOn", on); glUniform3f(p.of("uColour"), (float) red, (float) green, (float) blue); glDrawArraysInstanced(GL_TRIANGLE_STRIP, 0, 4, k);
    }

    @Override public void draw(double dt, long utc, long local, double right, double top) {
        if (!(dt > 0)) dt = 0; dt = Math.min(dt, .1); time += dt; up += dt; strike += dt; begin(); if (playing && (filled || t > TAP)) t += dt; if (playing) film(); if (playing && t >= DONE) stop();
        double on = playing ? (filled ? soft(TAP, TAP + .10, t) * (1 - soft(LAST - .40, LAST - .02, t)) : 0) : 0, calm = playing ? t < END ? 1 - soft(TAP, TAP + .25, t) : soft(LAST, LAST + .8, t) : 1; double l = far(0) * calm, r = far(1) * calm, flash = .30 * (l + r);
        if (!(Math.abs(right) < 90) || !(Math.abs(top) < 90)) right = top = 0;
        if (on < 1) night(l, r, (.16 + .13 * Math.sin(time * 1.15) + .30 * (l + r)) * calm, right / 22 * .034 * calm, -top / 22 * .034 * calm, Math.min(1, soft(-.05, .75, up) + .8 * (pulse(up, .03, .09) + .7 * pulse(up, .17, .26))));
        if (on > 0) { glEnable(GL_BLEND); double d = digits(); kit.film.use().map("uFilm", 0, shot[turn]).map("uNoise", 5, kit.map[HammerKit.NOISE]).set("uShift", 0, 0).set("uOn", on).set("uTime", time % 97).set("uShade", d * (.60 - .35 * Math.min(1, pulse(t, BOLTS[0], BOLTS[1]) + soft(END - .3, END, t)))); quad(); }
        if (!playing || t < LEAVE) { dial(local, 0, 0, flash, 1 - (playing ? soft(TAP, TAP + .45, t) : 0)); return; }
        if (t < LEAVE + 2.1) { double q = (t - LEAVE) / .80 * 1.15; dial(local, q > 1.2 ? 3 : 1, q, 0, 1 - soft(TAP, TAP + .45, t)); grains(1, q, .80 / 1.15, .92, .90, .84); }
        else if (t > END + .1) { double q = (t - BACK) / 1.05 * 1.15; dial(local, t > BACK ? q > 2.4 ? 0 : 2 : 3, q, 0, soft(END + 1.3, END + 2., t)); if (q < 1.15) grains(-1, q, 1.05 / 1.15, .70, .86, 1.); }
        if (digits() > .004) word(1, Hands.clock(local, to24), .79, .90, .95, 1, digits());
    }

    private double digits() { return soft(OUT + .2, OUT + .9, t) * (1 - soft(END - .45, END - .1, t)); }

    /** Puts the newest picture of the film on the chip, if there is a new one. */
    private void film() {
        if (film == null || film.why() != null) { playing = false; strike = 0; strong = 1; return; } if (t > LAST + .1 && filled) return;
        Film.Shot s = film.take(number()); if (s == null) return; turn = (turn + 1) % shot.length; Kit.Picture p = s.picture; glActiveTexture(GL_TEXTURE0);      // three in turn, so the chip never has to wait for one it is still drawing with
        if (shot[turn] == 0) { shot[turn] = Gfx.texture(GL_LINEAR, GL_LINEAR); glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, p.w, p.h, 0, GL_RGBA, GL_UNSIGNED_BYTE, p.rgba); } else { glBindTexture(GL_TEXTURE_2D, shot[turn]); glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, p.w, p.h, GL_RGBA, GL_UNSIGNED_BYTE, p.rgba); }
        film.back(s); filled = true;
    }

    @Override public void ambient(long utc, long local) {
        begin(); stop(); long m = local / 60000; double x = Math.rint(2 * Math.sin(m * 2.4)) * point, y = Math.rint(2 * Math.cos(m * 2.4)) * point;      // the quiet picture wanders a little, so no point of the glass wears out
        glEnable(GL_BLEND); local = Math.floorDiv(local, 60000L) * 60000; angles[0] = (float) Hands.hour(local); angles[1] = (float) Hands.minute(local);
        kit.marks.use().map("uMarks", 0, kit.map[HammerKit.QUIET]).map("uQuiet", 4, kit.map[HammerKit.QUIET]).whole("uTurn", 0).set("uWay", 0).set("uFlash", 0).set("uShift", x, y); quad();
        Gfx.Program p = kit.hand.use().map("uQuiet", 4, kit.map[HammerKit.QUIET]).whole("uTurn", 0).set("uWay", 0).set("uFlash", 0).set("uPoint", point).set("uShift", x, y).set("uOff", 0, 0).whole("uKind", 4); for (int k = 0; k < 2; k++) { place(p, k); p.set("uLong", .06, HammerKit.HAND[k][1]); quad(); } p.set("uLong", -.04, .04).set("uWide", .04, .04).whole("uKind", 5); quad();
        up = 0;
    }

    @Override public void still(long utc, long local, boolean dim) { double a = up, b = time, c = strike; boolean p = playing; up = 9; time = 2; strike = 9; playing = false; if (dim) { ambient(utc, local); } else { begin(); night(.12, .05, .34, 0, 0, 1); dial(local, 0, 0, .05, 1); } up = a; time = b; strike = c; playing = p; }

    @Override public void rehearse() {
        begin(); night(.5, .5, .5, 0, 0, .5); dial(0, 1, .5, 0, 1); dial(0, 2, .5, 0, 1); grains(1, .6, 1, 1, 1, 1); grains(-1, .6, 1, 1, 1, 1); word(1, "0:0", .8, 1, 1, 1, 1); glEnable(GL_BLEND); kit.film.use().map("uFilm", 0, kit.map[HammerKit.BASE]).map("uNoise", 5, kit.map[HammerKit.NOISE]).set("uShift", 0, 0).set("uOn", .5).set("uTime", 0).set("uShade", .5); quad();
    }

    /** For tests. */
    boolean ready(int n) { return film != null && film.await(n, 20); }

    double moment() { return t; }

    String trouble() { return film == null ? null : film.why(); }
}
