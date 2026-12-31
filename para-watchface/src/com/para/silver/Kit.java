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

    static final int LIGHT = 512, DATE_W = 160, DATE_H = 96;
    final byte[] drops; private byte[] light, dates; int room; final int[] date = new int[31];
    Gfx.Program splat, level, edge, taut, drift, first, wave, nearby, skin, field, shade, carve, last;

    Kit(Files f) throws IOException { drops = all(f.open("drops.bin")); light = all(f.open("light.bin")); dates = all(f.open("dates.bin")); warm(); }

    /** Android turns code into fast code only after it has run for a while. So the liquid is tried out beside the loading, and flows at its proper speed when it is first seen. */
    private void warm() {
        Thread t = new Thread(new Runnable() { @Override public void run() { long end = System.nanoTime() + 600000000L; Liquid l = liquid(); ByteBuffer b = ByteBuffer.allocateDirect(l.n * 16).order(ByteOrder.nativeOrder()); for (int i = 0; i < 900 && System.nanoTime() < end; i++) { l.advance(i < 450 ? 0 : 14, 0); if (i % 5 == 0) { b.clear(); l.surface(b); } } } }, "warm"); t.setDaemon(true); t.start();
    }

    private static byte[] all(InputStream in) throws IOException { try { ByteArrayOutputStream o = new ByteArrayOutputStream(1 << 20); byte[] b = new byte[65536]; for (int n; (n = in.read(b)) > 0; ) o.write(b, 0, n); return o.toByteArray(); } finally { in.close(); } }

    Liquid liquid() { return new Liquid(ByteBuffer.wrap(drops)); }

    private static ByteBuffer direct(byte[] b, int at, int n) { ByteBuffer d = ByteBuffer.allocateDirect(n).order(ByteOrder.nativeOrder()); d.put(b, at, n); d.flip(); return d; }

    void load() {
        room = Gfx.texture(GL_LINEAR_MIPMAP_LINEAR, GL_LINEAR); int at = 0, step = 0; for (int n = LIGHT; n > 0; n /= 2, step++) { glTexImage2D(GL_TEXTURE_2D, step, GL_RGB9_E5, n, n, 0, GL_RGB, GL_UNSIGNED_INT_5_9_9_9_REV, direct(light, at, n * n * 4)); at += n * n * 4; } light = null;
        for (int i = 0, n = DATE_W * DATE_H * 4; i < 31; i++) { date[i] = Gfx.texture(GL_LINEAR, GL_LINEAR); glTexImage2D(GL_TEXTURE_2D, 0, GL_RG16F, DATE_W, DATE_H, 0, GL_RG, GL_HALF_FLOAT, direct(dates, i * n, n)); } dates = null;
        String v = Shaders.FULL_V, t = Shaders.TILE_V; splat = Gfx.program(Shaders.SPLAT_V, Shaders.SPLAT_F); level = Gfx.program(t, Shaders.LEVEL_F); edge = Gfx.program(t, Shaders.EDGE_F); taut = Gfx.program(t, Shaders.TAUT_F); drift = Gfx.program(t, Shaders.DRIFT_F); first = Gfx.program(t, Shaders.FIRST_F); wave = Gfx.program(t, Shaders.WAVE_F); nearby = Gfx.program(v, Shaders.NEARBY_F); skin = Gfx.program(t, Shaders.SKIN_F);
        field = Gfx.program(t, Shaders.FIELD_F); shade = Gfx.program(t, Shaders.SHADE_F); carve = Gfx.program(v, Shaders.CARVE_F); last = Gfx.program(v, Shaders.FINAL_F); int e = glGetError(); if (e != 0) throw new IllegalStateException("graphics loading " + Integer.toHexString(e)); glFlush();
    }
}
