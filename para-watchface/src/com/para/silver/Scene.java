package com.para.silver;

import static android.opengl.GLES30.*;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.FloatBuffer;
import java.util.concurrent.Future;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;

/** The whole face: works out where the silver is and draws it. */
final class Scene {
    private static final int N = 320, TILES = 18, PLOTS = 20; private static final double DX = 320. / N, TILE = 450. / TILES, PLOT = 320. / PLOTS, QUICKEST = .60 * DX / 118;
    private static final float[] CLEAR = {0, 0, 0, 0}, OUTSIDE = {-177, -12, 0, 1}, DRY = {-12, 0, 0, 1}, FLAT = {-67.24f, 0, 0, 1}, BARE = {-165.64f, -12, 0, 1};
    private final Kit kit; final Liquid liquid; final Silver silver = new Silver(); private final Dial dial; private final ByteBuffer points, plots = room(PLOTS), tiles = room(TILES); private final boolean[] lies = new boolean[TILES * TILES], wet = new boolean[TILES * TILES], damp = new boolean[PLOTS * PLOTS];
    private Gfx.Sheet crowd, even, edge, flowA, flowB, nearA, nearB, skin, field, metal, near, far; private final Gfx.Sheet[] less = new Gfx.Sheet[5]; private int nothing, mould, pointBuffer, pointArray, tileBuffer, tileArray, tileCount, plotBuffer, plotArray, plotCount, width, height; private double px, spare, settled, clock; private long lastSecond = -1, moulded = -1; private boolean fresh, lively = true; private int count;

    Scene(Kit k) { kit = k; dial = new Dial(k.files); liquid = k.liquid(); points = ByteBuffer.allocateDirect(liquid.n * 16).order(ByteOrder.nativeOrder()); }

    /** What belongs to this drawing context alone. */
    void attach() {
        nothing = Gfx.nothing(); pointBuffer = Gfx.buffer(); tileBuffer = Gfx.buffer(); pointArray = Gfx.array(pointBuffer, 4); tileArray = Gfx.array(tileBuffer, 2); plotBuffer = Gfx.buffer(); plotArray = Gfx.array(plotBuffer, 2);
        crowd = new Gfx.Sheet(N, N, true, false); even = new Gfx.Sheet(N, N, true, false); edge = new Gfx.Sheet(N, N, true, false); flowA = new Gfx.Sheet(N, N, true, false); flowB = new Gfx.Sheet(N, N, true, false); skin = new Gfx.Sheet(N, N, true, false); nearA = new Gfx.Sheet(N / 4, N / 4, true, false); nearB = new Gfx.Sheet(N / 4, N / 4, true, false); mould = Gfx.texture(GL_NEAREST, GL_NEAREST); fresh = true;
    }

    void size(int w, int h) {
        if (w == width && h == height || w <= 0 || h <= 0) return; if (field != null) pictures(false);
        width = w; height = h; px = 450. / Math.min(w, h); pictures(true); moulded = -1; glBindFramebuffer(GL_FRAMEBUFFER, 0);
    }

    /** Makes or gives back everything that has the size of the screen. */
    private void pictures(boolean on) {
        if (!on) { field.free(); metal.free(); near.free(); far.free(); for (Gfx.Sheet s : less) s.free(); return; } int w = width, h = height; field = sheet(w, h); metal = sheet(w, h); for (int i = 0; i < less.length; i++) { w = (w + 1) / 2; h = (h + 1) / 2; less[i] = sheet(w, h); if (i == 0) near = sheet(w, h); if (i == 2) far = sheet(w, h); }
    }

    private static Gfx.Sheet sheet(int w, int h) { return new Gfx.Sheet(w, h, true, false); }

    /** Gives everything back, on the context that made it. */
    void free() { await(); if (field != null) pictures(false); field = null; for (Gfx.Sheet s : new Gfx.Sheet[]{crowd, even, edge, flowA, flowB, nearA, nearB, skin}) s.free(); glDeleteTextures(1, new int[]{mould}, 0); glDeleteBuffers(3, new int[]{pointBuffer, tileBuffer, plotBuffer}, 0); }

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
        double[] t = Dial.turns(local); if (clock < 0) silver.wake(t[0], t[1]); clock = 1; dt = Math.min(Math.max(dt, 0), .1); long s = local / 1000; if (s != lastSecond) { if (lastSecond >= 0 && silver.age > 1) silver.ripple(0, 0, s % 60 == 0 ? .62 : .09); lastSecond = s; }
        await(); if (moved) settled = 0; else settled += dt; if (settled < 1.2 || fresh) flow(dt); spare = Math.min(spare + dt, .1); final int steps = (int) (spare / Liquid.DT); spare -= steps * Liquid.DT;
        silver.advance(dt, t[0], t[1], right, top); silver.tell(t[0], t[1], t[2]); if (silver.age < 1.8) mould(local); prepare();
        metal(Dial.day(local), right, top); last(Liquid.ease(0, .35, silver.age), .95 * (1 - Liquid.ease(.55, 1.6, silver.age)), right, top); lively = silver.busy() || liquid.apart || liquid.wild > .05; if (steps > 0) work = helper.submit(() -> move(steps, right, top));
    }

    /** One complete picture, for the list of faces. */
    void still(long local) {
        double[] t = Dial.turns(local); await(); liquid.rest(); move(0, 0, 0); fresh = true; for (int i = 0; i < 24; i++) flow(1 / 30.); silver.rest(t[0], t[1]); silver.advance(.5, t[0], t[1], 0, 0); silver.tell(t[0], t[1], t[2]); prepare(); metal(Dial.day(local), 0, 0); last(1, 0, 0, 0); clock = -1;
    }

    /** Looks at the picture that has just been drawn. Null if there is silver to be seen, or else what can be said about where it was lost. */
    String examine() {
        ByteBuffer b = ByteBuffer.allocateDirect(width * height * 4).order(ByteOrder.nativeOrder()); glBindFramebuffer(GL_FRAMEBUFFER, 0); glReadPixels(0, 0, width, height, GL_RGBA, GL_UNSIGNED_BYTE, b); int lit = 0; for (int i = 0; i < width * height; i++) if (Math.max(b.get(4 * i) & 255, b.get(4 * i + 2) & 255) > 70) lit++;
        double all = width * height / 100., share = lit / all; if (share > 3) return null; StringBuilder s = new StringBuilder(); s.append("dark ").append(round(share)); int k = 0; double x = width * .5 + silver.hands[5] * 60 / px, y = height * .5 + silver.hands[4] * 60 / px;
        for (Gfx.Sheet p : new Gfx.Sheet[]{field, metal, near, skin}) { p.begin(); int u = (int) (x * p.w / width), v = (int) (y * p.h / height); if (p == skin) { u = N / 2; v = N / 2; } FloatBuffer f = ByteBuffer.allocateDirect(16).order(ByteOrder.nativeOrder()).asFloatBuffer(); glReadPixels(u, v, 1, 1, GL_RGBA, GL_FLOAT, f); s.append(" ").append("FMNS".charAt(k++)).append(round(f.get(0))).append(",").append(round(f.get(1))); }
        glBindFramebuffer(GL_FRAMEBUFFER, 0); for (int i = 0, e; i < 6 && (e = glGetError()) != 0; i++) s.append(" e").append(Integer.toHexString(e)); return s.append(" ").append(glGetString(GL_RENDERER)).append(" ").append(glGetString(GL_VERSION)).toString();
    }

    private static double round(double v) { return Math.rint(v * 10) / 10; }

    // ---- the skin of the liquid ----

    private void full(Gfx.Sheet to) { to.begin(CLEAR); glDrawArrays(GL_TRIANGLES, 0, 3); }

    /** Draws only where there is liquid. */
    private void wet(Gfx.Sheet to, float[] empty) { to.begin(empty); glDrawArrays(GL_TRIANGLES, 0, plotCount * 6); }

    private void flow(double dt) {
        if (moved || fresh) { points.rewind(); plots.rewind(); Gfx.fill(pointBuffer, points, GL_DYNAMIC_DRAW); Gfx.fill(plotBuffer, plots, GL_DYNAMIC_DRAW); } glDisable(GL_DEPTH_TEST); glDisable(GL_BLEND);
        crowd.begin(CLEAR); glEnable(GL_BLEND); glBlendFunc(GL_ONE, GL_ONE); kit.splat.use().set("uSize", 2 * 2.15 * Liquid.S / DX); glBindVertexArray(pointArray); glDrawArrays(GL_POINTS, 0, liquid.n); glDisable(GL_BLEND); glBindVertexArray(plotArray);
        dry(kit.level).set("uWay", 1, 0).map("uA", 0, crowd.texture); wet(edge, CLEAR); kit.level.set("uWay", 0, 1).map("uA", 0, edge.texture); wet(even, CLEAR); dry(kit.edge).set("uDx", DX).map("uA", 0, even.texture); wet(crowd, DRY); dry(kit.taut).set("uWay", 1, 0).map("uA", 0, crowd.texture); wet(even, DRY); kit.taut.set("uWay", 0, 1).map("uA", 0, even.texture); wet(edge, DRY);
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

    private void tile() {
        Silver s = silver; System.arraycopy(wet, 0, lies, 0, lies.length); cover(0, 0, 24); for (int i = 0; i < 2; i++) for (double q = 0; q <= s.hands[4 * i + 2] + 4; q += 8) cover(q * s.hands[4 * i + 1], q * s.hands[4 * i], 19);
        for (int i = 0; i < 12; i++) if (i != 6) for (int q = 146; q < 182; q += 11) cover(q * Math.sin(i * Math.PI / 6), q * Math.cos(i * Math.PI / 6), 13); cover(-9, -164, 12); cover(9, -164, 12); for (int i = 0; i < 11; i++) if (s.trail[4 * i + 2] > .05) cover(s.trail[4 * i], s.trail[4 * i + 1], s.trail[4 * i + 2] * s.trail[4 * i + 3] + 5); for (int i = 0; i < s.blobCount; i++) cover(s.blobs[4 * i], s.blobs[4 * i + 1], s.blobs[4 * i + 2] + 5);
        tileCount = lay(lies, TILES, tiles); Gfx.fill(tileBuffer, tiles, GL_DYNAMIC_DRAW);
    }

    private Gfx.Program eye(Gfx.Program p) { return p.use().set("uPx", px).set("uHalf", width * .5, height * .5); }

    /** The room turns against the watch when the wrist is tilted. */
    private static double[] lamp(double right, double top) { double ax = Math.toRadians(-top * 1.25), ay = Math.toRadians(right * 1.25), ca = Math.cos(ax), sa = Math.sin(ax), cb = Math.cos(ay), sb = Math.sin(ay); return new double[]{cb, sb * sa, sb * ca, 0, ca, -sa, -sb, cb * sa, cb * ca}; }

    private void metal(int day, double right, double top) {
        tile(); glBindVertexArray(tileArray); field.begin(OUTSIDE); Silver s = silver;
        Gfx.Program p = eye(kit.field).set("uMove", 0, 0).set("uSpan", 225).many("uB", 4, s.blobs).whole("uN", s.blobCount).many("uHand", 4, s.hands).many("uForm", 4, s.forms).many("uPool", 4, s.pool).many("uPool2", 4, s.pool2).many("uTrail", 4, s.trail).floats("uMark", s.marks).set("uDay", s.day).set("uMid", s.middle[0], s.middle[1]); p.map("uDate", 0, kit.date[day - 1]).map("uSkin", 1, skin.texture); glDrawArrays(GL_TRIANGLES, 0, tileCount * 6);
        metal.begin(CLEAR); p = eye(kit.shade).set("uMove", 0, 0).set("uSpan", 225).set("uSize", width, height).set("uTime", s.time()).set("uSwell", .105).set("uSharp", -.3).many("uRip", 4, s.rings).rows("uLamp", lamp(right, top)); p.map("uF", 0, field.texture).map("uEnv", 1, kit.room); glDrawArrays(GL_TRIANGLES, 0, tileCount * 6); glBindVertexArray(nothing); shine();
    }

    /** What the glass mirrors of the silver: a close shine and a wide one. */
    private void shine() {
        Gfx.Sheet from = metal; for (Gfx.Sheet s : less) { kit.half.use().set("uSize", s.w, s.h).map("uA", 0, from.texture); full(s); from = s; }
        double k = 1 / px; kit.glow.use().set("uSize", near.w, near.h).set("uWide", 1.14 * k, 3 * k).three("uPart", .22, .33, .45).map("uA", 0, less[0].texture).map("uB", 1, less[1].texture).map("uC", 2, less[2].texture); full(near); kit.glow.set("uSize", far.w, far.h).set("uWide", 2.3 * k, 0).three("uPart", .4, .6, 0).map("uA", 0, less[3].texture).map("uB", 1, less[4].texture); full(far);
    }

    /** The outlines of the always-on picture stay for a moment as moulds that the silver runs into, so the time can be read at once. */
    private void mould(long local) {
        long m = local / 60000; if (m == moulded) return; moulded = m; dial.draw(Math.min(width, height), local, 0, 0); int n = Math.min(width, height); dial.mould.rewind(); glActiveTexture(GL_TEXTURE0); glBindTexture(GL_TEXTURE_2D, mould); glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, n, n, 0, GL_RGBA, GL_UNSIGNED_BYTE, dial.mould);
    }

    private void last(double light, double from, double right, double top) {
        glBindFramebuffer(GL_FRAMEBUFFER, 0); glViewport(0, 0, width, height); glClearColor(0, 0, 0, 1); glClear(GL_COLOR_BUFFER_BIT); Gfx.Program p = eye(kit.last).set("uSize", width, height).set("uLight", light).set("uFrom", from).set("uGrain", ++count % 7 * 5.588).rows("uLamp", lamp(right, top)); p.map("uM", 0, metal.texture).map("uEnv", 1, kit.room).map("uCarve", 2, kit.carve).map("uMould", 3, mould).map("uNear", 4, near.texture).map("uFar", 5, far.texture); glDrawArrays(GL_TRIANGLES, 0, 3); glActiveTexture(GL_TEXTURE0);
    }
}
