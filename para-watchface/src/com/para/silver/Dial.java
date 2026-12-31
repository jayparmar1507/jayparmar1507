package com.para.silver;

import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.time.LocalDate;

/** The outlines of the hands, the marks and the date, worked out without the graphics chip. They are the always-on picture, what the glass shows until the silver is ready, and the moulds that the silver runs into. The shapes are the same as in the shader for the silver. */
final class Dial {
    private static final double T = 1.15, LEAST = -12 * T; private static final int W = Kit.DATE_W, H = Kit.DATE_H; private static final long DAY = 86400000L;
    private final Kit.Files files; private final Silver silver = new Silver(); private final float[] date = new float[W * H]; private int day = -1, n; private double px, sx, sy; private float[] sum;
    /** Four bytes a point, from the bottom row up, before the eye's curve: the moulds. */ ByteBuffer mould;
    /** Finished colours, from the top row down. */ int[] picture;
    /** How many points lie inside an outline. */ int area;

    Dial(Kit.Files f) { files = f; }

    /** The hour, the minute and the second hand in turns. */
    static double[] turns(long local) { long d = Math.floorMod(local, DAY); return new double[]{d % 43200000 / 43200000., d % 3600000 / 3600000., d % 60000 / 60000.}; }

    static int day(long local) { return LocalDate.ofEpochDay(Math.floorDiv(local, DAY)).getDayOfMonth(); }

    /** size: points from side to side. right, up: moved by so many points. */
    void draw(int size, long local, int right, int up) {
        if (size != n) { n = size; sum = new float[n * n]; picture = new int[n * n]; mould = ByteBuffer.allocateDirect(n * n * 4).order(ByteOrder.nativeOrder()); } px = 450. / n; sx = right; sy = up; java.util.Arrays.fill(sum, 0); java.util.Arrays.fill(picture, 0xff000000); for (int i = 0; i < n * n; i++) mould.putInt(4 * i, 0); area = 0;
        double[] t = turns(local); silver.rest(t[0], t[1]); silver.tell(t[0], t[1], t[2]); if (day(local) != day) numbers(day(local));
        for (int i = 0; i < 2; i++) hand(silver.hands, silver.forms, i); drop(0, 0, silver.pool[0]);
        for (int i = 0; i < 12; i++) if (i != 6) { boolean big = i % 3 == 0; double a = i * Math.PI / 6, from = big ? 147 : 156, c = Math.cos(a), s = Math.sin(a), r = big ? 3.7 : 3; if (i == 0) { bar(-5.6, from, -5.6, 177, r); bar(5.6, from, 5.6, 177, r); } else bar(from * s, from * c, 177 * s, 177 * c, r); }
        for (int j = 0; j < n; j++) for (int i = 0; i < n; i++) {
            float v = sum[j * n + i]; double x = x(i), y = y(j), e = v > 0 ? T * Math.log(v) : -99; if (day > 0 && Math.abs(x) < 20 && Math.abs(y + 164) < 12) e = Math.max(e, number(x, y)); double c = Math.min(Math.max(e / px + .5, 0), 1); if (c <= 0) continue; if (e > 0) area++;
            double rim = 1 - Liquid.ease(.8, 1.5, e), g = 1 - Liquid.ease(203, 214, Math.hypot(x, y)), r = .215 * rim + .006, k = .255 * rim + .0075, b = .315 * rim + .01; int at = 4 * ((n - 1 - j) * n + i); mould.put(at, part(r * c)).put(at + 1, part(k * c)).put(at + 2, part(b * c)).put(at + 3, part(c));
            picture[j * n + i] = 0xff000000 | (part(eye(r * g, c)) & 255) << 16 | (part(eye(k * g, c)) & 255) << 8 | part(eye(b * g, c)) & 255;
        }
    }

    private double x(int i) { return (i + .5 - n * .5 - sx) * px; }

    private double y(int j) { return (n * .5 - j - .5 - sy) * px; }

    private static byte part(double v) { return (byte) Math.round(255 * Math.min(Math.max(v, 0), 1)); }

    /** The same curve as at the end of the shaders. */
    private static double eye(double c, double cover) { c = c / (1 + c * .06) * .92; return Math.pow(Math.min(Math.max(c * (2.51 * c + .03) / (c * (2.43 * c + .59) + .14), 0), 1) * cover, 1 / 2.2); }

    private void put(int at, double e) { if (e > LEAST) sum[at] += (float) Math.exp(Math.min(e / T, 40)); }

    private int first(double v) { return Math.max(0, (int) Math.floor(v)); }

    private int last(double v) { return Math.min(n - 1, (int) Math.ceil(v)); }

    /** A line with round ends. */
    private void bar(double ax, double ay, double bx, double by, double r) {
        double q = r + 8, l = Math.max((bx - ax) * (bx - ax) + (by - ay) * (by - ay), 1e-9); int i0 = first((Math.min(ax, bx) - q) / px + n * .5 + sx), i1 = last((Math.max(ax, bx) + q) / px + n * .5 + sx), j0 = first(n * .5 - sy - (Math.max(ay, by) + q) / px), j1 = last(n * .5 - sy - (Math.min(ay, by) - q) / px);
        for (int j = j0; j <= j1; j++) for (int i = i0; i <= i1; i++) { double x = x(i) - ax, y = y(j) - ay, t = Math.min(Math.max((x * (bx - ax) + y * (by - ay)) / l, 0), 1), dx = x - t * (bx - ax), dy = y - t * (by - ay); put(j * n + i, (r * r - dx * dx - dy * dy) / (2 * r)); }
    }

    private void drop(double x, double y, double r) { bar(x, y, x, y, r); }

    /** A tear drawn out from the pool: thin neck, full body, fine tip. */
    private void hand(float[] h, float[] f, int k) {
        double c = h[4 * k], s = h[4 * k + 1], l = h[4 * k + 2], a = f[4 * k], b = f[4 * k + 1], d = f[4 * k + 2], q = 16, way = Math.log(.5) / Math.log(f[4 * k + 3]); int i0 = first((Math.min(0, l * s) - q) / px + n * .5 + sx), i1 = last((Math.max(0, l * s) + q) / px + n * .5 + sx), j0 = first(n * .5 - sy - (Math.max(0, l * c) + q) / px), j1 = last(n * .5 - sy - (Math.min(0, l * c) - q) / px);
        for (int j = j0; j <= j1; j++) for (int i = i0; i <= i1; i++) { double x = x(i), y = y(j), u = x * c - y * s, v = x * s + y * c; if (Math.abs(u) > q) continue; double w = Math.min(Math.max(v, 0), l), t = w / l, r = a + (d - a) * Liquid.ease(0, 1, t) + (b - (a + d) * .5) * Math.pow(Math.max(Math.sin(Math.PI * Math.pow(Math.max(t, 1e-4), way)), 1e-4), 1.55); put(j * n + i, (r * r - u * u - (v - w) * (v - w)) / (2 * r)); }
    }

    /** Reads how far each point near the date is inside its numbers. Without the file there is simply no date. */
    private void numbers(int d) {
        day = 0; try { InputStream in = files.open("dates.bin"); try { long skip = (d - 1L) * W * H * 4; while (skip > 0) { long k = in.skip(skip); if (k <= 0) throw new IOException("short"); skip -= k; } byte[] b = new byte[W * H * 4]; for (int at = 0, k; at < b.length; at += k) if ((k = in.read(b, at, b.length - at)) <= 0) throw new IOException("short"); for (int i = 0; i < W * H; i++) date[i] = half(b[4 * i] & 255 | (b[4 * i + 1] & 255) << 8); day = d; } finally { in.close(); } } catch (IOException e) { day = -d; }
    }

    private static float half(int h) { int e = h >> 10 & 31, m = h & 1023; double v = e == 0 ? m / 1024. * Math.pow(2, -14) : (1 + m / 1024.) * Math.pow(2, e - 15); return (float) ((h & 32768) != 0 ? -v : v); }

    private double number(double x, double y) { double u = Math.min(Math.max((x / 40 + .5) * W - .5, 0), W - 1.001), v = Math.min(Math.max((.5 - (y + 164) / 24) * H - .5, 0), H - 1.001); int i = (int) u, j = (int) v; double a = u - i, b = v - j; return (date[j * W + i] * (1 - a) + date[j * W + i + 1] * a) * (1 - b) + (date[(j + 1) * W + i] * (1 - a) + date[(j + 1) * W + i + 1] * a) * b; }
}
