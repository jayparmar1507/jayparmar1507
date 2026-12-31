package com.para.silver;

import static android.opengl.GLES30.*;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.time.LocalDate;
import java.util.concurrent.Future;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;

/** The whole face: works out where the silver is and draws it. */
final class Scene {
    private static final int N = 320, TILES = 18, PLOTS = 20; private static final double DX = 320. / N, TILE = 450. / TILES, PLOT = 320. / PLOTS, QUICKEST = .60 * DX / 118; private static final long DAY = 86400000L;
    private static final float[] CLEAR = {0, 0, 0, 0}, OUTSIDE = {-177, -12, 0, 1}, DRY = {-12, 0, 0, 1}, FLAT = {-67.24f, 0, 0, 1}, BARE = {-165.64f, -12, 0, 1};
    private final Kit kit; final Liquid liquid; final Silver silver = new Silver(), whole = new Silver(); private final ByteBuffer points, plots = room(PLOTS), tiles = room(TILES); private final boolean[] lies = new boolean[TILES * TILES], wet = new boolean[TILES * TILES], damp = new boolean[PLOTS * PLOTS];
    private Gfx.Sheet crowd, even, edge, flowA, flowB, nearA, nearB, skin, field, metal, carve, mould; private int nothing, pointBuffer, pointArray, tileBuffer, tileArray, tileCount, plotBuffer, plotArray, plotCount, width, height; private double px, spare, settled, clock; private long lastSecond = -1, moulded = -1; private boolean fresh, carved, lively = true; private int count;

    Scene(Kit k) { kit = k; liquid = k.liquid(); points = ByteBuffer.allocateDirect(liquid.n * 16).order(ByteOrder.nativeOrder()); }

    /** What belongs to this drawing context alone. */
    void attach() {
        nothing = Gfx.nothing(); pointBuffer = Gfx.buffer(); tileBuffer = Gfx.buffer(); pointArray = Gfx.array(pointBuffer, 4); tileArray = Gfx.array(tileBuffer, 2); plotBuffer = Gfx.buffer(); plotArray = Gfx.array(plotBuffer, 2);
        crowd = new Gfx.Sheet(N, N, true, false); even = new Gfx.Sheet(N, N, true, false); edge = new Gfx.Sheet(N, N, true, false); flowA = new Gfx.Sheet(N, N, true, false); flowB = new Gfx.Sheet(N, N, true, false); skin = new Gfx.Sheet(N, N, true, false); nearA = new Gfx.Sheet(N / 4, N / 4, true, false); nearB = new Gfx.Sheet(N / 4, N / 4, true, false); fresh = true;
    }

    void size(int w, int h) {
        if (w == width && h == height || w <= 0 || h <= 0) return; if (field != null) { field.free(); metal.free(); carve.free(); mould.free(); }
        width = w; height = h; px = 450. / Math.min(w, h); field = new Gfx.Sheet(w, h, true, false); metal = new Gfx.Sheet(w, h, true, true); carve = new Gfx.Sheet(w, h, false, false); mould = new Gfx.Sheet(w, h, false, false); carved = false; moulded = -1; glBindFramebuffer(GL_FRAMEBUFFER, 0);
    }

    /** Something moves fast, so more pictures are worth their price. */
    boolean busy() { return lively; }

    /** The drops set out to become the time. */
    void wake() { await(); liquid.wake(); move(0, 0, 0); lastSecond = -1; fresh = true; spare = 0; settled = 0; clock = -1; }

    /** A finger, in pixels from the top left. */
    void touch(double x, double y) { double a = (x - width * .5) * px, b = (height * .5 - y) * px; if (Math.hypot(a, b) > 206) return; await(); liquid.touch(a, b); silver.ripple(a, b, .55); }

    // ---- the liquid is worked out beside the drawing, on the other half of the processor, one picture ahead ----

    private final ThreadPoolExecutor helper = new ThreadPoolExecutor(1, 1, 3, TimeUnit.SECONDS, new LinkedBlockingQueue<Runnable>(), r -> { Thread t = new Thread(r, "silver"); t.setDaemon(true); t.setPriority(8); return t; }); { helper.allowCoreThreadTimeOut(true); }
    private Future<?> work; private boolean moved; private double cost = .0008; /** For tests: always the full number of steps, however long they take. */ boolean patient;

    private void await() { if (work == null) return; try { work.get(); } catch (InterruptedException e) { Thread.currentThread().interrupt(); throw new IllegalStateException(e); } catch (java.util.concurrent.ExecutionException e) { throw new IllegalStateException(e.getCause()); } finally { work = null; } }

    private void move(int steps, double right, double top) {
        moved = steps == 0; long t = System.nanoTime(); int done = 0; for (int i = 0; i < steps; i++) { if (!patient && i > 1 && cost * (i + 1) > .021) break; moved |= !liquid.asleep(); liquid.advance(right, top); moved |= !liquid.asleep(); done++; } if (done > 0 && moved) cost += ((System.nanoTime() - t) / 1e9 / done - cost) * .1; if (!moved) return;
        points.clear(); liquid.surface(points); points.flip(); java.util.Arrays.fill(wet, false); java.util.Arrays.fill(damp, false); for (int i = 0; i < liquid.n; i++) { double x = points.getFloat(16 * i), y = points.getFloat(16 * i + 4); cover(wet, TILES, x, y, 11); cover(damp, PLOTS, x, y, 13); } plotCount = lay(damp, PLOTS, plots);
    }

    // ---- pictures ----

    void draw(double dt, long local, double right, double top) {
        double[] t = time(local); if (clock < 0) silver.wake(t[0], t[1]); clock = 1; dt = Math.min(Math.max(dt, 0), .1); long s = local / 1000; if (s != lastSecond) { if (lastSecond >= 0 && silver.age > 1) silver.ripple(0, 0, s % 60 == 0 ? .62 : .09); lastSecond = s; }
        await(); if (moved) settled = 0; else settled += dt; if (settled < 1.2 || fresh) flow(dt); spare = Math.min(spare + dt, .1); final int steps = (int) (spare / Liquid.DT); spare -= steps * Liquid.DT;
        silver.advance(dt, t[0], t[1], right, top); silver.tell(t[0], t[1], t[2]); if (silver.age < 1.8) mould(local, t); prepare();
        metal(silver, day(local), 1, 0, 0, 0, right, top); glBindTexture(GL_TEXTURE_2D, metal.texture); glGenerateMipmap(GL_TEXTURE_2D); last(Liquid.ease(0, .35, silver.age), 0, .95 * (1 - Liquid.ease(.55, 1.6, silver.age)), 0, 0, right, top); lively = silver.busy() || liquid.apart || liquid.wild > .05; if (steps > 0) work = helper.submit(() -> move(steps, right, top));
    }

    /** The always-on picture: thin outlines, moved a little every minute to spare the screen. */
    void ambient(long local) {
        double[] t = time(local); long m = local / 60000; double sx = Math.rint(3 * Math.sin(m * 2.4)), sy = Math.rint(3 * Math.cos(m * 2.4)); whole.rest(t[0], t[1]); whole.tell(t[0], t[1], t[2]); java.util.Arrays.fill(whole.trail, 0); prepare(); metal(whole, day(local), 0, 1, sx, sy, 0, 0); last(1, 1, 0, sx, sy, 0, 0);
    }

    /** One complete picture, for the list of faces. */
    void still(long local, boolean dim) {
        if (dim) { ambient(local); return; } double[] t = time(local); await(); liquid.rest(); move(0, 0, 0); fresh = true; for (int i = 0; i < 24; i++) flow(1 / 30.); silver.rest(t[0], t[1]); silver.advance(.5, t[0], t[1], 0, 0); silver.tell(t[0], t[1], t[2]); prepare();
        metal(silver, day(local), 1, 0, 0, 0, 0, 0); glBindTexture(GL_TEXTURE_2D, metal.texture); glGenerateMipmap(GL_TEXTURE_2D); last(1, 0, 0, 0, 0, 0, 0); clock = -1;
    }

    /** The hour, the minute and the second hand in turns. */
    private static double[] time(long local) { long d = Math.floorMod(local, DAY); return new double[]{d % 43200000 / 43200000., d % 3600000 / 3600000., d % 60000 / 60000.}; }

    private static int day(long local) { return LocalDate.ofEpochDay(Math.floorDiv(local, DAY)).getDayOfMonth(); }

    // ---- the skin of the liquid ----

    private void full(Gfx.Sheet to) { to.begin(CLEAR); glDrawArrays(GL_TRIANGLES, 0, 3); }

    /** Draws only where there is liquid. */
    private void wet(Gfx.Sheet to, float[] empty) { to.begin(empty); glDrawArrays(GL_TRIANGLES, 0, plotCount * 6); }

    private void flow(double dt) {
        if (moved || fresh) { points.rewind(); plots.rewind(); Gfx.fill(pointBuffer, points, GL_DYNAMIC_DRAW); Gfx.fill(plotBuffer, plots, GL_DYNAMIC_DRAW); } glDisable(GL_DEPTH_TEST); glDisable(GL_BLEND);
        crowd.begin(CLEAR); glEnable(GL_BLEND); glBlendFunc(GL_ONE, GL_ONE); kit.splat.use().set("uSize", 2 * 2.15 * Liquid.S / DX); glBindVertexArray(pointArray); glDrawArrays(GL_POINTS, 0, liquid.n); glDisable(GL_BLEND); glBindVertexArray(plotArray);
        dry(kit.level).map("uA", 0, crowd.texture); wet(even, CLEAR); dry(kit.edge).set("uDx", DX).map("uA", 0, even.texture); wet(crowd, DRY); dry(kit.taut).set("uWay", 1, 0).map("uA", 0, crowd.texture); wet(even, DRY); kit.taut.set("uWay", 0, 1).map("uA", 0, even.texture); wet(edge, DRY);
        double left = Math.min(dt, .07); if (fresh) { fresh = false; dry(kit.first).map("uE", 1, edge.texture); wet(flowA, FLAT); } else { dry(kit.drift).set("uDx", DX).set("uDt", left).map("uE", 1, edge.texture).map("uA", 0, flowA.texture); wet(flowB, FLAT); swap(); }
        int k = Math.max(1, (int) Math.ceil(left / QUICKEST)); dry(kit.wave).set("uDx", DX).set("uDt", left / k).set("uThick", 13 + 9 * (1 - Liquid.ease(1, 2, silver.age))).map("uE", 1, edge.texture); for (int i = 0; i < k; i++) { kit.wave.map("uA", 0, flowA.texture); wet(flowB, FLAT); swap(); }
        glBindVertexArray(nothing); kit.nearby.use().set("uFirst", 1).map("uA", 0, edge.texture); full(nearA); kit.nearby.set("uFirst", 0).set("uWay", 1, 0).map("uA", 0, nearA.texture); full(nearB); kit.nearby.set("uWay", 0, 1).map("uA", 0, nearB.texture); full(nearA);
        glBindVertexArray(plotArray); dry(kit.skin).map("uA", 0, flowA.texture).map("uE", 1, edge.texture).map("uK", 2, nearA.texture); wet(skin, BARE); glBindVertexArray(nothing);
    }

    private static Gfx.Program dry(Gfx.Program p) { return p.use().set("uMove", 0, 0).set("uSpan", 160); }

    private void swap() { Gfx.Sheet s = flowA; flowA = flowB; flowB = s; }

    // ---- the silver ----

    private void prepare() { glDisable(GL_DEPTH_TEST); glDisable(GL_BLEND); glDisable(GL_SCISSOR_TEST); glBindVertexArray(nothing); }

    /** Marks the squares that something touches. */
    private static void cover(boolean[] on, int n, double x, double y, double r) { double side = n == TILES ? TILE : PLOT, h = n * side * .5; int a = clip((x - r + h) / side, n), b = clip((x + r + h) / side, n), c = clip((y - r + h) / side, n), d = clip((y + r + h) / side, n); for (int j = c; j <= d; j++) for (int i = a; i <= b; i++) on[j * n + i] = true; }

    private void cover(double x, double y, double r) { cover(lies, TILES, x, y, r); }

    private static int clip(double v, int n) { return Math.min(Math.max((int) Math.floor(v), 0), n - 1); }

    private static ByteBuffer room(int n) { return ByteBuffer.allocateDirect(n * n * 48).order(ByteOrder.nativeOrder()); }

    /** Writes the marked squares down as rectangles, neighbours in a row as one. */
    private static int lay(boolean[] on, int n, ByteBuffer to) {
        float side = (float) (n == TILES ? TILE : PLOT), h = n * side * .5f; int k = 0; to.clear(); for (int j = 0; j < n; j++) for (int i = 0; i < n; i++) if (on[j * n + i]) { int e = i; while (e < n && on[j * n + e]) e++; float a = i * side - h, b = j * side - h, c = e * side - h, d = b + side; to.putFloat(a).putFloat(b).putFloat(c).putFloat(b).putFloat(a).putFloat(d).putFloat(a).putFloat(d).putFloat(c).putFloat(b).putFloat(c).putFloat(d); k++; i = e; } to.flip(); return k;
    }

    private void tile(Silver s, boolean pond) {
        if (pond) System.arraycopy(wet, 0, lies, 0, lies.length); else java.util.Arrays.fill(lies, false); cover(0, 0, 24); for (int i = 0; i < 2; i++) for (double q = 0; q <= s.hands[4 * i + 2] + 4; q += 8) cover(q * s.hands[4 * i + 1], q * s.hands[4 * i], 19);
        for (int i = 0; i < 12; i++) if (i != 6) for (int q = 146; q < 182; q += 11) cover(q * Math.sin(i * Math.PI / 6), q * Math.cos(i * Math.PI / 6), 13); cover(-9, -164, 12); cover(9, -164, 12); for (int i = 0; i < 11; i++) if (s.trail[4 * i + 2] > .05) cover(s.trail[4 * i], s.trail[4 * i + 1], s.trail[4 * i + 2] * s.trail[4 * i + 3] + 5); for (int i = 0; i < s.blobCount; i++) cover(s.blobs[4 * i], s.blobs[4 * i + 1], s.blobs[4 * i + 2] + 5);
        tileCount = lay(lies, TILES, tiles); Gfx.fill(tileBuffer, tiles, GL_DYNAMIC_DRAW);
    }

    private Gfx.Program eye(Gfx.Program p, double sx, double sy) { return p.use().set("uPx", px).set("uHalf", width * .5 + sx, height * .5 + sy); }

    /** The room turns against the watch when the wrist is tilted. */
    private static double[] lamp(double right, double top) { double ax = Math.toRadians(-top * 1.25), ay = Math.toRadians(right * 1.25), ca = Math.cos(ax), sa = Math.sin(ax), cb = Math.cos(ay), sb = Math.sin(ay); return new double[]{cb, sb * sa, sb * ca, 0, ca, -sa, -sb, cb * sa, cb * ca}; }

    private void metal(Silver s, int day, double pond, double aod, double sx, double sy, double right, double top) {
        tile(s, pond > 0); double mx = 2 * sx / width, my = 2 * sy / height; glBindVertexArray(tileArray); field.begin(OUTSIDE);
        Gfx.Program p = eye(kit.field, sx, sy).set("uMove", mx, my).set("uSpan", 225).many("uB", 4, s.blobs).whole("uN", s.blobCount).many("uHand", 4, s.hands).many("uForm", 4, s.forms).many("uPool", 4, s.pool).many("uPool2", 4, s.pool2).many("uTrail", 4, s.trail).floats("uMark", s.marks).set("uDay", s.day).set("uPond", pond).set("uMid", s.middle[0], s.middle[1]); p.map("uDate", 0, kit.date[day - 1]).map("uSkin", 1, skin.texture); glDrawArrays(GL_TRIANGLES, 0, tileCount * 6);
        (aod > 0 && pond == 0 && moulding ? mould : metal).begin(CLEAR); p = eye(kit.shade, sx, sy).set("uMove", mx, my).set("uSpan", 225).set("uSize", width, height).set("uTime", s.time()).set("uSwell", .105).set("uAod", aod).set("uSharp", -.3).many("uRip", 4, s.rings).rows("uLamp", lamp(right, top)); p.map("uF", 0, field.texture).map("uEnv", 1, kit.room); glDrawArrays(GL_TRIANGLES, 0, tileCount * 6); glBindVertexArray(nothing);
    }

    private boolean moulding;

    /** The outlines of the always-on picture stay for a moment as moulds that the silver runs into, so the time can be read at once. */
    private void mould(long local, double[] t) {
        long m = local / 60000; if (m == moulded) return; moulded = m; whole.rest(t[0], t[1]); whole.tell(t[0], t[1], t[2]); java.util.Arrays.fill(whole.trail, 0); prepare(); moulding = true; metal(whole, day(local), 0, 1, 0, 0, 0, 0); moulding = false;
    }

    private void last(double light, double aod, double from, double sx, double sy, double right, double top) {
        if (!carved) { carved = true; float[] c = new float[48]; for (int i = 0; i < 16; i++) for (int j = 0; j < 3; j++) c[3 * i + j] = (float) Liquid.CUP[i][j]; eye(kit.carve, 0, 0).many("uCup", 3, c); full(carve); }
        glBindFramebuffer(GL_FRAMEBUFFER, 0); glViewport(0, 0, width, height); glClearColor(0, 0, 0, 1); glClear(GL_COLOR_BUFFER_BIT); Gfx.Program p = eye(kit.last, sx, sy).set("uSize", width, height).set("uLight", light).set("uAod", aod).set("uFrom", from).set("uGrain", aod > 0 ? 0 : ++count % 7 * 5.588).rows("uLamp", lamp(right, top)); p.map("uM", 0, metal.texture).map("uEnv", 1, kit.room).map("uCarve", 2, carve.texture).map("uMould", 3, mould.texture); glDrawArrays(GL_TRIANGLES, 0, 3); glActiveTexture(GL_TEXTURE0);
    }
}
