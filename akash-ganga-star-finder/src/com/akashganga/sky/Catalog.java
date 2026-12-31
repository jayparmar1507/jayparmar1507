package com.akashganga.sky;

import java.io.BufferedReader;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.ArrayList;
import java.util.List;

/** Stars, figures and names, read once from the app's own files. Nothing is downloaded. */
final class Catalog {
    interface Files { InputStream open(String name) throws IOException; }

    static final class Figure { String name, indian; double[] middle; }

    ByteBuffer stars, lines;
    int bright, all, segments;
    final List<Thing> things = new ArrayList<Thing>();
    final List<Figure> figures = new ArrayList<Figure>();
    final List<String[]> places = new ArrayList<String[]>();
    Thing moon, sun, heart;
    /** Which picture last moved the planets: the face on the wrist and its picture in the list may stand at different times. */
    Object by;
    final Thing[] planets = new Thing[8];

    Catalog(Files files) throws IOException {
        ByteBuffer s = bytes(files.open("stars.bin")); bright = s.getInt(); all = s.getInt(); stars = rest(s);
        ByteBuffer l = bytes(files.open("lines.bin")); segments = l.getInt(); lines = widened(l, segments);
        for (String[] f : rows(files.open("figures.tsv"))) {
            Figure g = new Figure(); g.name = f[0]; g.indian = f[1]; g.middle = vector(f, 2); figures.add(g);
        }
        for (String[] f : rows(files.open("targets.tsv"))) {
            Thing t = new Thing(); t.kind = Thing.STAR; t.name = f[0]; t.indian = f[1]; t.home = f[2]; t.figure = Integer.parseInt(f[3]); t.fixed = Astro.unit(vector(f, 4));
            t.magnitude = Double.parseDouble(f[7]); t.colour = Double.parseDouble(f[8]); t.about = f[9]; t.lightYears = Double.parseDouble(f[10]);
            t.size = f[9].contains("supergiant") ? 60 : f[9].contains("giant") ? 55 : 49; things.add(t);
        }
        places.addAll(rows(files.open("places.tsv")));
        String[][] p = {{"Mercury", "Budh", "mercury", "44"}, {"Venus", "Shukra", "venus", "56"}, null, {"Mars", "Mangal", "mars", "54"}, {"Jupiter", "Guru", "jupiter", "70"}, {"Saturn", "Shani", "saturn", "50"}, {"Uranus", "Arun", "uranus", "50"}, {"Neptune", "Varun", "neptune", "50"}};
        for (int i = 0; i < 8; i++) if (p[i] != null) { planets[i] = add(Thing.PLANET, p[i][0], p[i][1], p[i][2], Float.parseFloat(p[i][3])); planets[i].planet = i; }
        moon = add(Thing.MOON, "Moon", "Chandra", "moon", 69); sun = add(Thing.SUN, "Sun", "Surya", null, 66); sun.colour = .65;
        heart = add(Thing.GALAXY, "Sagittarius A*", "Heart of Akash Ganga", null, 34); heart.lightYears = 26700; heart.magnitude = 1.5;
        double a = 266.41683 * Astro.RAD, d = -29.00781 * Astro.RAD; heart.fixed = new double[]{Math.cos(d) * Math.cos(a), Math.cos(d) * Math.sin(a), Math.sin(d)};
    }

    private Thing add(int kind, String name, String indian, String picture, float size) {
        Thing t = new Thing(); t.kind = kind; t.name = name; t.indian = indian; t.picture = picture; t.size = size; things.add(t); return t;
    }

    private static double[] vector(String[] f, int i) { return new double[]{Double.parseDouble(f[i]), Double.parseDouble(f[i + 1]), Double.parseDouble(f[i + 2])}; }

    static List<String[]> rows(InputStream in) throws IOException {
        List<String[]> out = new ArrayList<String[]>(); BufferedReader r = new BufferedReader(new InputStreamReader(in, "UTF-8"));
        try { for (String l; (l = r.readLine()) != null; ) if (l.length() > 0) out.add(l.split("\t", -1)); } finally { r.close(); }
        return out;
    }

    static ByteBuffer bytes(InputStream in) throws IOException {
        ByteArrayOutputStream o = new ByteArrayOutputStream(); byte[] b = new byte[16384];
        try { for (int n; (n = in.read(b)) > 0; ) o.write(b, 0, n); } finally { in.close(); }
        return ByteBuffer.wrap(o.toByteArray()).order(ByteOrder.LITTLE_ENDIAN);
    }

    private static ByteBuffer rest(ByteBuffer s) { ByteBuffer d = ByteBuffer.allocateDirect(s.remaining()).order(ByteOrder.nativeOrder()); while (s.remaining() >= 4) d.putFloat(s.getFloat()); d.flip(); return d; }

    /** Every line becomes two triangles: both ends, then which corner, which figure, and whether it ends at a star. */
    private static ByteBuffer widened(ByteBuffer s, int n) {
        ByteBuffer d = ByteBuffer.allocateDirect(n * 240).order(ByteOrder.nativeOrder()); float[] v = new float[8]; int[] end = {0, 1, 1, 0, 1, 0}, side = {-1, -1, 1, -1, 1, 1};
        for (int i = 0; i < n; i++) { for (int k = 0; k < 8; k++) v[k] = s.getFloat(); for (int c = 0; c < 6; c++) { for (int k = 0; k < 6; k++) d.putFloat(v[k]); d.putFloat(end[c]).putFloat(side[c]).putFloat(v[6]).putFloat(v[7]); } }
        d.flip(); return d;
    }

    /** Moves the Sun, the Moon and the planets to where they are now, and turns the whole sky for this place. */
    void update(double days, double latitude, double longitude) {
        double[] world = Astro.toWorld(days, latitude, longitude), s = Astro.sun(days);
        set(sun, world, s, Astro.length(s), null); sun.magnitude = -26;
        for (Thing t : planets) if (t != null) {
            double[] v = Astro.planet(t.planet, days), l = {s[0] - v[0], s[1] - v[1], s[2] - v[2]}; double d = Astro.length(v), r = Astro.length(l), phase = Math.acos(Astro.clamp(-Astro.dot(Astro.unit(v), Astro.unit(l)), -1, 1)) / Astro.RAD;
            set(t, world, v, d, l); t.magnitude = BRIGHT[t.planet] + 5 * Math.log10(r * d) + FALL[t.planet] * phase;
        }
        double[] m = Astro.moon(days), up = Astro.apply(world, m); up[2] -= 6371; double d = Astro.length(up); m = Astro.apply(Astro.transposed(world), up);
        double[] l = {s[0] * 149597870 - m[0], s[1] * 149597870 - m[1], s[2] * 149597870 - m[2]}; set(moon, world, m, d, l); moon.magnitude = -12;
        for (Thing t : things) if (t.kind == Thing.STAR || t.kind == Thing.GALAXY) t.now = Astro.apply(world, t.fixed);
    }

    private static final double[] BRIGHT = {-.4, -4.4, 0, -1.5, -9.4, -8.9, -7.2, -6.9}, FALL = {.035, .012, 0, .016, .005, .04, 0, 0};

    private static void set(Thing t, double[] world, double[] v, double distance, double[] light) {
        t.fixed = Astro.unit(v); t.now = Astro.unit(Astro.apply(world, t.fixed)); t.distance = distance; if (light != null) t.light = Astro.unit(light);
    }

    /** Part of the disc that is lit, 0 to 1. */
    static double lit(Thing t) { return (1 - Astro.dot(t.fixed, t.light)) / 2; }
}
