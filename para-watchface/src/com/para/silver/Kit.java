package com.para.silver;

import static android.opengl.GLES30.*;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;

/** Programs, the light of the room and the numbers of the date: made once, used by the face on the wrist and by its picture in the list of faces. */
final class Kit {
    interface Files { InputStream open(String name) throws IOException; }

    static final int LIGHT = 512, DATE_W = 160, DATE_H = 96, CARVE = 450;
    final byte[] drops; final Files files; private byte[] light, dates, glass; /** What is being made, for the case that it never ends. */ volatile String step = "files"; int room, carve; final int[] date = new int[31];
    Gfx.Program splat, level, edge, taut, drift, first, wave, nearby, skin, field, shade, half, glow, last;

    Kit(Files f) throws IOException { files = f; drops = all(f.open("drops.bin")); light = all(f.open("light.bin")); dates = all(f.open("dates.bin")); glass = all(f.open("glass.bin")); warm(); }

    /** Android turns code into fast code only after it has run for a while. So the liquid is tried out beside the loading, and flows at its proper speed when it is first seen. */
    private void warm() {
        Thread t = new Thread(new Runnable() { @Override public void run() { long end = System.nanoTime() + 600000000L; Liquid l = liquid(); ByteBuffer b = ByteBuffer.allocateDirect(l.n * 16).order(ByteOrder.nativeOrder()); for (int i = 0; i < 900 && System.nanoTime() < end; i++) { l.advance(i < 450 ? 0 : 14, 0); if (i % 5 == 0) { b.clear(); l.surface(b); } } } }, "warm"); t.setDaemon(true); t.start();
    }

    private static byte[] all(InputStream in) throws IOException { try { ByteArrayOutputStream o = new ByteArrayOutputStream(1 << 20); byte[] b = new byte[65536]; for (int n; (n = in.read(b)) > 0; ) o.write(b, 0, n); return o.toByteArray(); } finally { in.close(); } }

    Liquid liquid() { return new Liquid(ByteBuffer.wrap(drops)); }

    private static ByteBuffer direct(byte[] b, int at, int n) { ByteBuffer d = ByteBuffer.allocateDirect(n).order(ByteOrder.nativeOrder()); d.put(b, at, n); d.flip(); return d; }

    /** May run on any thread that has a drawing context sharing with the one that draws. */
    void load() {
        step = "light"; room = Gfx.texture(GL_LINEAR_MIPMAP_LINEAR, GL_LINEAR); int at = 0, step = 0; for (int n = LIGHT; n > 0; n /= 2, step++) { glTexImage2D(GL_TEXTURE_2D, step, GL_RGB9_E5, n, n, 0, GL_RGB, GL_UNSIGNED_INT_5_9_9_9_REV, direct(light, at, n * n * 4)); at += n * n * 4; } light = null;
        for (int i = 0, n = DATE_W * DATE_H * 4; i < 31; i++) { date[i] = Gfx.texture(GL_LINEAR, GL_LINEAR); glTexImage2D(GL_TEXTURE_2D, 0, GL_RG16F, DATE_W, DATE_H, 0, GL_RG, GL_HALF_FLOAT, direct(dates, i * n, n)); } dates = null;
        carve = Gfx.texture(GL_LINEAR, GL_LINEAR); glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, CARVE, CARVE, 0, GL_RGBA, GL_UNSIGNED_BYTE, direct(glass, 0, CARVE * CARVE * 4)); glass = null;
        splat = make("splat", Shaders.SPLAT_V, Shaders.SPLAT_F); level = make("level", Shaders.TILE_V, Shaders.LEVEL_F); edge = make("edge", Shaders.TILE_V, Shaders.EDGE_F); taut = make("taut", Shaders.TILE_V, Shaders.TAUT_F); drift = make("drift", Shaders.TILE_V, Shaders.DRIFT_F); first = make("first", Shaders.TILE_V, Shaders.FIRST_F); wave = make("wave", Shaders.TILE_V, Shaders.WAVE_F); nearby = make("nearby", Shaders.FULL_V, Shaders.NEARBY_F); skin = make("skin", Shaders.TILE_V, Shaders.SKIN_F); field = make("field", Shaders.TILE_V, Shaders.FIELD_F); shade = make("shade", Shaders.TILE_V, Shaders.SHADE_F); half = make("half", Shaders.FULL_V, Shaders.HALF_F); glow = make("glow", Shaders.FULL_V, Shaders.GLOW_F); last = make("last", Shaders.FULL_V, Shaders.FINAL_F);
        int e = glGetError(); if (e != 0) throw new IllegalStateException("graphics loading " + Integer.toHexString(e)); glFlush();
    }

    private Gfx.Program make(String name, String vertex, String fragment) { step = name; return Gfx.program(vertex, fragment); }
}
