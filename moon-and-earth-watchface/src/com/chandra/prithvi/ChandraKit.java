package com.chandra.prithvi;

import static android.opengl.GLES30.*;

import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;

/** The Moon's ground and the light round the watch. */
final class ChandraKit implements Kit {
    private static final int SIZE = 2048, LIGHT = 256, DATES_W = 512, DATES_H = 160;
    private ByteBuffer slopes, horizons, brights, light, dates; int slope, horizon, bright, room, date; Gfx.Program moon, dial;

    ChandraKit(Kit.Files f) throws IOException { slopes = all(f, "slope.eac", mips(16)); horizons = all(f, "horizon.eac", mips(16)); brights = all(f, "bright.eac", mips(8)); int n = 0; for (int s = LIGHT; s > 0; s /= 2) n += s * s * 4; light = all(f, "light.bin", n); dates = all(f, "dates.bin", DATES_W * DATES_H); }

    /** The length of all sizes of one picture; block: bytes for four by four points. */
    private static int mips(int block) { int n = 0; for (int s = SIZE; s > 0; s /= 2) n += ((s + 3) / 4) * ((s + 3) / 4) * block; return n; }

    private static ByteBuffer all(Kit.Files f, String name, int n) throws IOException {
        InputStream in = f.open("chandra/" + name); try { ByteBuffer b = ByteBuffer.allocateDirect(n).order(ByteOrder.nativeOrder()); byte[] part = new byte[65536]; for (int k; b.hasRemaining() && (k = in.read(part, 0, Math.min(part.length, b.remaining()))) > 0; ) b.put(part, 0, k); if (b.hasRemaining()) throw new IOException(name + " is too short"); b.flip(); return b; } finally { in.close(); }
    }

    private static int map(ByteBuffer b, int format, int block) {
        int t = Gfx.texture(GL_LINEAR_MIPMAP_LINEAR, GL_LINEAR); for (int s = SIZE, step = 0; s > 0; s /= 2, step++) { int n = ((s + 3) / 4) * ((s + 3) / 4) * block; ByteBuffer d = b.slice(); d.limit(n); glCompressedTexImage2D(GL_TEXTURE_2D, step, format, s, s, 0, n, d); b.position(b.position() + n); } return t;
    }

    /** May run on a thread of its own: leaves only pictures and programs, which contexts share, and is finished when it returns. */
    @Override public void load() {
        slope = map(slopes, GL_COMPRESSED_RG11_EAC, 16); horizon = map(horizons, GL_COMPRESSED_RG11_EAC, 16); bright = map(brights, GL_COMPRESSED_R11_EAC, 8); slopes = horizons = brights = null;
        room = Gfx.texture(GL_LINEAR_MIPMAP_LINEAR, GL_LINEAR); for (int s = LIGHT, step = 0; s > 0; s /= 2, step++) { ByteBuffer d = light.slice().order(ByteOrder.nativeOrder()); glTexImage2D(GL_TEXTURE_2D, step, GL_RGB9_E5, s, s, 0, GL_RGB, GL_UNSIGNED_INT_5_9_9_9_REV, d); light.position(light.position() + s * s * 4); } light = null;
        date = Gfx.texture(GL_LINEAR, GL_LINEAR); glTexImage2D(GL_TEXTURE_2D, 0, GL_R8, DATES_W, DATES_H, 0, GL_RED, GL_UNSIGNED_BYTE, dates); dates = null;
        moon = Gfx.program(ChandraShaders.FULL_V, ChandraShaders.MOON_F); dial = Gfx.program(ChandraShaders.FULL_V, ChandraShaders.DIAL_F); int e = glGetError(); if (e != 0) throw new IllegalStateException("graphics loading the Moon " + Integer.toHexString(e)); glFinish();
    }

    @Override public Stage stage() { return new ChandraScene(this); }
}
