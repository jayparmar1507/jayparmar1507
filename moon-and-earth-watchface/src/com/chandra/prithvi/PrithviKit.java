package com.chandra.prithvi;

import static android.opengl.GLES30.*;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;

/** The maps of the Earth, the ground of the Moon, the light of the room and the numbers of the date: loaded once for all pictures of this face. */
final class PrithviKit implements Kit {
    private Picture day, sky, moon, light; private byte[] dates; int land, maps, ground, room, date; Gfx.Program face;

    PrithviKit(Files f) throws IOException { day = f.picture("prithvi/earth.jpg"); sky = f.picture("prithvi/earth.png"); moon = f.picture("prithvi/ground.png"); light = f.picture("prithvi/light.png"); dates = all(f.open("prithvi/dates.bin")); }

    private static byte[] all(InputStream in) throws IOException { try { ByteArrayOutputStream o = new ByteArrayOutputStream(1 << 19); byte[] b = new byte[65536]; for (int n; (n = in.read(b)) > 0; ) o.write(b, 0, n); return o.toByteArray(); } finally { in.close(); } }

    private static ByteBuffer direct(byte[] b, int at, int n) { ByteBuffer d = ByteBuffer.allocateDirect(n).order(ByteOrder.nativeOrder()); d.put(b, at, n); d.flip(); return d; }

    private static int picture(Picture p, boolean round) { int t = Gfx.texture(GL_LINEAR_MIPMAP_LINEAR, GL_LINEAR); if (round) glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT); glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, p.w, p.h, 0, GL_RGBA, GL_UNSIGNED_BYTE, p.rgba); glGenerateMipmap(GL_TEXTURE_2D); return t; }

    @Override public void load() {
        glActiveTexture(GL_TEXTURE0); land = picture(day, true); day = null; maps = picture(sky, true); sky = null; ground = picture(moon, false); moon = null; room = picture(light, false); light = null;
        date = Gfx.texture(GL_LINEAR, GL_LINEAR); glTexImage2D(GL_TEXTURE_2D, 0, GL_R8, 896, 224, 0, GL_RED, GL_UNSIGNED_BYTE, direct(dates, 0, dates.length)); dates = null;
        face = Gfx.program(PrithviShaders.FULL_V, PrithviShaders.FACE_F); int e = glGetError(); if (e != 0) throw new IllegalStateException("graphics loading the Earth " + Integer.toHexString(e)); glFlush();
    }

    @Override public Stage stage() { return new PrithviStage(this); }
}
