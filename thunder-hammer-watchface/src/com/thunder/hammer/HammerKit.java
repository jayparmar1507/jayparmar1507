package com.thunder.hammer;

import static android.opengl.GLES30.*;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.Random;

/** The night scene in four lights, the marks, the letters and the sand: loaded once for all pictures of this face. */
final class HammerKit implements Kit {
    /** Hour, minute and second hand: where they begin and end, and half their width there. The rim of the dial is one. */
    static final float[][] HAND = {{-.10f, .50f, .021f, .012f}, {-.12f, .80f, .0155f, .007f}, {-.17f, .86f, .0032f, .0016f}};
    static final int GRAINS = 3600, ROW = 36;
    final Files files; private Picture[] pictures; private byte[] sheet; private ByteBuffer sand; final int[] map = new int[7]; static final int BASE = 0, LEFT = 1, RIGHT = 2, RUNE = 3, MARKS = 4, QUIET = 5, NOISE = 6; private static final String[] NAMES = {"night", "left", "right", "rune", "marks", "quiet", "noise"};
    int letters, grains; Gfx.Program night, film, marks, hand, dust, words; final float[][][] glyph = new float[2][128][];

    HammerKit(Files f) throws IOException {
        files = f; pictures = new Picture[NAMES.length]; for (int i = 0; i < NAMES.length; i++) pictures[i] = f.picture(NAMES[i] + ".png"); sheet = all(f.open("letters.bin")); if (sheet.length < 1000) throw new IOException("the letters are cut short");
        Random r = new Random(9); sand = ByteBuffer.allocateDirect(GRAINS * ROW).order(ByteOrder.nativeOrder());
        for (int i = 0; i < GRAINS; i++) { float q = (float) i / GRAINS; int k = q < .24 ? 0 : q < .60 ? 1 : q < .70 ? 2 : 3; if (k < 3) sand.putFloat(k).putFloat(r.nextFloat()).putFloat(r.nextFloat() * 2 - 1); else { boolean big = q < .93; int n = r.nextInt(big ? 12 : 60); sand.putFloat(3).putFloat((float) (n / (big ? 12. : 60) + (r.nextFloat() * 2 - 1) * (big ? .0011 : .0003))).putFloat(big ? .83f + .105f * r.nextFloat() : .915f + .02f * r.nextFloat()); }
            for (int j = 0; j < 2; j++) sand.putFloat((float) r.nextGaussian()); for (int j = 0; j < 4; j++) sand.putFloat(r.nextFloat()); }
        sand.flip();
    }

    private static byte[] all(InputStream in) throws IOException { try { ByteArrayOutputStream o = new ByteArrayOutputStream(1 << 17); byte[] b = new byte[16384]; for (int n; (n = in.read(b)) > 0; ) o.write(b, 0, n); return o.toByteArray(); } finally { in.close(); } }

    @Override public void load() {
        glActiveTexture(GL_TEXTURE0); for (int i = 0; i < map.length; i++) { Picture p = pictures[i]; map[i] = Gfx.texture(GL_LINEAR, GL_LINEAR); if (i == NOISE) { glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT); } glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, p.w, p.h, 0, GL_RGBA, GL_UNSIGNED_BYTE, p.rgba); pictures[i] = null; }
        // the letters: the size of the sheet and how many there are, then for each one its set, its sign, its place, its size and how far to the next, two bytes each
        int w = two(0), h = two(1), n = two(2), from = 6 + n * 14; for (int i = 0; i < n; i++) { int o = 3 + i * 7; glyph[two(o)][two(o + 1)] = new float[]{(float) two(o + 2) / w, (float) two(o + 3) / h, (float) two(o + 4) / w, (float) two(o + 5) / h, two(o + 4), two(o + 5), two(o + 6) / 64f}; }
        ByteBuffer d = ByteBuffer.allocateDirect(w * h).order(ByteOrder.nativeOrder()); d.put(sheet, from, w * h); d.flip(); sheet = null; letters = Gfx.texture(GL_LINEAR, GL_LINEAR); glPixelStorei(GL_UNPACK_ALIGNMENT, 1); glTexImage2D(GL_TEXTURE_2D, 0, GL_R8, w, h, 0, GL_RED, GL_UNSIGNED_BYTE, d); glPixelStorei(GL_UNPACK_ALIGNMENT, 4);
        grains = Gfx.buffer(); Gfx.fill(grains, sand, GL_STATIC_DRAW); glBindBuffer(GL_ARRAY_BUFFER, 0); sand = null;
        night = Gfx.program(Shaders.GLASS_V, Shaders.NIGHT_F); film = Gfx.program(Shaders.GLASS_V, Shaders.FILM_F); marks = Gfx.program(Shaders.GLASS_V, Shaders.MARKS_F); hand = Gfx.program(Shaders.HAND_V, Shaders.HAND_F); dust = Gfx.program(Shaders.SAND_V, Shaders.SAND_F); words = Gfx.program(Shaders.WORDS_V, Shaders.WORDS_F);
        int e = glGetError(); if (e != 0) throw new IllegalStateException("graphics loading the night " + Integer.toHexString(e)); glFlush();
    }

    private int two(int i) { return (sheet[2 * i] & 255) << 8 | sheet[2 * i + 1] & 255; }

    @Override public Stage stage() { return new HammerStage(this); }
}
