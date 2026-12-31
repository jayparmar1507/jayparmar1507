package com.akashganga.sky;

import static android.opengl.GLES30.*;

import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/** Thin layer over the graphics chip: programs, pictures and letters. Drawing is done on one thread; loading may go on beside it on another. */
final class Gfx {
    interface Pictures { void upload(String file) throws IOException; boolean ready(String file); }

    /** What the first picture needs: the dial as it looks on the always-on display. */
    static final String[] OPENING = {"dial/galaxy_aod.png", "dial/frame_aod.png", "dial/parts.png", "dial/room.png", "moon_s.jpg", "ring.png", "mercury.jpg", "venus.jpg", "earth.jpg", "mars.jpg", "jupiter.jpg", "saturn.jpg"};
    static final String[] ALL = {"galaxy.jpg", "letters.png", "land.png", "ring.png", "moon.jpg", "jupiter.jpg", "saturn.jpg", "mars.jpg", "venus.jpg", "mercury.jpg", "uranus.jpg", "neptune.jpg"};
    /** What the dial and the first look at the sky need before anything moves; the rest follows a little later. */
    static final String[] FIRST = {"galaxy.jpg", "letters.png", "ring.png", "mercury.jpg", "venus.jpg", "earth.jpg", "mars.jpg", "jupiter.jpg", "saturn.jpg"};

    static final class Program {
        final int id; private final Map<String, Integer> at = new HashMap<String, Integer>();
        Program(int id) { this.id = id; }
        int of(String n) { Integer i = at.get(n); if (i == null) { i = glGetUniformLocation(id, n); at.put(n, i); } return i; }
        Program use() { glUseProgram(id); return this; }
        Program set(String n, double v) { glUniform1f(of(n), (float) v); return this; }
        Program set(String n, double x, double y) { glUniform2f(of(n), (float) x, (float) y); return this; }
        Program set(String n, double x, double y, double z) { glUniform3f(of(n), (float) x, (float) y, (float) z); return this; }
        Program set(String n, double x, double y, double z, double w) { glUniform4f(of(n), (float) x, (float) y, (float) z, (float) w); return this; }
        Program floats(String n, float[] v) { glUniform1fv(of(n), v.length, v, 0); return this; }
        Program rows(String n, double[] m) { float[] f = new float[9]; for (int i = 0; i < 9; i++) f[i] = (float) m[i]; glUniformMatrix3fv(of(n), 1, true, f, 0); return this; }
        Program many(String n, int size, float[] v) { if (size == 3) glUniform3fv(of(n), v.length / 3, v, 0); else glUniform4fv(of(n), v.length / 4, v, 0); return this; }
        Program map(String n, int unit) { glUniform1i(of(n), unit); return this; }
    }

    private static final class Letter { float advance, x, y; int u, v, w, h; }

    private final Pictures pictures;
    private final Map<String, Integer> maps = new ConcurrentHashMap<String, Integer>();
    private final Letter[][] letters = new Letter[2][8230];
    private final ByteBuffer words = ByteBuffer.allocateDirect(700 * 6 * 36).order(ByteOrder.nativeOrder());
    private int wordBuffer, wordCount;
    /** Belongs to the picture being drawn now, like the scale. */
    int wordArray;
    /** Real pixels for each unit of the 450-wide drawing. */
    double scale = 1;
    Program sky, land, star, line, sun, ball, hole, glow, aim, shade, dress, text, pic, wake;
    /** The materials of the dial. */
    Program well, wire, gold, pins, signs, stone, hand, hub, rim, spark, shadow, ink, wave;

    Gfx(Pictures pictures, Catalog.Files files) throws IOException {
        this.pictures = pictures;
        for (String[] f : Catalog.rows(files.open("letters.tsv"))) {
            Letter l = new Letter(); l.advance = Float.parseFloat(f[2]); l.u = Integer.parseInt(f[3]); l.v = Integer.parseInt(f[4]); l.w = Integer.parseInt(f[5]); l.h = Integer.parseInt(f[6]); l.x = Float.parseFloat(f[7]); l.y = Float.parseFloat(f[8]);
            int c = Integer.parseInt(f[1]); if (c < 8230) letters[Integer.parseInt(f[0])][c] = l;
        }
    }

    /** Called for a fresh drawing context: just enough for the first picture. Like the rest, it may run on another thread that shares its memory. */
    void first() { maps.clear(); pic = program(Shaders.PIC_V, Shaders.PIC_F); ball = program(Shaders.SPOT_V, Shaders.BALL_F); hand = program(Jewels.HAND_V, Jewels.HAND_F); hub = program(Shaders.SPOT_V, Jewels.HUB_F); ink = program(Jewels.BAND_V, Jewels.INK_F); for (String f : OPENING) bind(0, f); }

    /** All other programs, and the pictures of the dial. */
    void rest() {
        sky = program(Shaders.FULL_V, Shaders.SKY_F); land = program(Shaders.FULL_V, Shaders.LAND_F); star = program(Shaders.STAR_V, Shaders.STAR_F); line = program(Shaders.LINE_V, Shaders.LINE_F);
        sun = program(Shaders.SPOT_V, Shaders.SUN_F); hole = program(Shaders.SPOT_V, Shaders.HOLE_F); glow = program(Shaders.SPOT_V, Shaders.GLOW_F); aim = program(Shaders.SPOT_V, Shaders.AIM_F);
        shade = program(Shaders.FULL_V, Shaders.SHADE_F); dress = program(Shaders.FULL_V, Shaders.DRESS_F); text = program(Shaders.TEXT_V, Shaders.TEXT_F);
        well = program(Shaders.SPOT_V, Jewels.WELL_F); wire = program(Jewels.BAND_V, Jewels.WIRE_F); gold = program(Jewels.BAND_V, Jewels.RING_F); pins = program(Jewels.BAND_V, Jewels.PINS_F); signs = program(Jewels.BAND_V, Jewels.SIGNS_F); stone = program(Jewels.STONE_V, Jewels.STONE_F); rim = program(Shaders.SPOT_V, Jewels.RIM_F); spark = program(Shaders.SPOT_V, Jewels.SPARK_F); shadow = program(Shaders.SPOT_V, Jewels.SHADOW_F); wave = program(Shaders.SPOT_V, Jewels.WAVE_F);
        wake = program(Shaders.SPOT_V, Shaders.WAKE_F);
        int[] b = new int[1]; glGenBuffers(1, b, 0); wordBuffer = b[0]; for (String f : Dial.SHEETS) bind(0, f); for (String f : FIRST) bind(0, f);
    }

    /** The part that belongs to the thread that draws. */
    int attach() { return array(wordBuffer, 36, 4, 0, 4, 16, 1, 32); }

    static int buffer(ByteBuffer data) {
        int[] b = new int[1]; glGenBuffers(1, b, 0); glBindBuffer(GL_ARRAY_BUFFER, b[0]); data.position(0); glBufferData(GL_ARRAY_BUFFER, data.limit(), data, GL_STATIC_DRAW); return b[0];
    }

    /** Layout given as pairs of size and byte offset. */
    static int array(int buffer, int stride, int... layout) {
        int[] a = new int[1]; glGenVertexArrays(1, a, 0); glBindVertexArray(a[0]); glBindBuffer(GL_ARRAY_BUFFER, buffer);
        for (int i = 0; i < layout.length / 2; i++) { glEnableVertexAttribArray(i); glVertexAttribPointer(i, layout[2 * i], GL_FLOAT, false, stride, layout[2 * i + 1]); }
        glBindVertexArray(0); return a[0];
    }

    static Program program(String vertex, String fragment) {
        int p = glCreateProgram(), v = shader(GL_VERTEX_SHADER, vertex), f = shader(GL_FRAGMENT_SHADER, fragment); int[] ok = new int[1];
        glAttachShader(p, v); glAttachShader(p, f); glLinkProgram(p); glGetProgramiv(p, GL_LINK_STATUS, ok, 0);
        if (ok[0] == 0) throw new IllegalStateException("link: " + glGetProgramInfoLog(p));
        glDeleteShader(v); glDeleteShader(f); return new Program(p);
    }

    private static int shader(int type, String source) {
        int s = glCreateShader(type); int[] ok = new int[1]; glShaderSource(s, source); glCompileShader(s); glGetShaderiv(s, GL_COMPILE_STATUS, ok, 0);
        if (ok[0] == 0) throw new IllegalStateException("shader: " + glGetShaderInfoLog(s));
        return s;
    }

    /** Moves one more unpacked picture onto the chip; false when all are there. */
    boolean warm() { for (String f : ALL) if (!maps.containsKey(f)) { if (pictures.ready(f)) bind(0, f); return true; } return false; }

    void bind(int unit, String file) {
        glActiveTexture(GL_TEXTURE0 + unit); Integer id = maps.get(file);
        if (id == null) {
            int[] t = new int[1]; glGenTextures(1, t, 0); id = t[0]; maps.put(file, id); glBindTexture(GL_TEXTURE_2D, id); boolean plain = file.startsWith("letters") || file.startsWith("dial"), flat = plain || file.startsWith("ring") || file.startsWith("signs");
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, plain ? GL_LINEAR : GL_LINEAR_MIPMAP_LINEAR); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, flat ? GL_CLAMP_TO_EDGE : GL_REPEAT); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
            try { pictures.upload(file); } catch (IOException e) { throw new IllegalStateException(file, e); }
            if (!plain) glGenerateMipmap(GL_TEXTURE_2D);
        } else glBindTexture(GL_TEXTURE_2D, id);
    }

    float width(String s, float size, int font, float spacing) { float w = 0; for (int i = 0; i < s.length(); i++) { Letter l = letter(font, s.charAt(i)); if (l != null) w += l.advance + spacing; } return Math.max(0, w - spacing) * size; }

    private Letter letter(int font, char c) { Letter l = c < 8230 ? letters[font][c] : null; return l == null ? letters[font]['?'] : l; }

    /** Queues words centred on x, sitting on y, turned by an angle; made smaller if they would be wider than the room given. */
    void write(String s, double x, double y, double size, int font, double spacing, double room, double angle, float r, float g, float b, double alpha) {
        if (alpha < .004 || s.length() == 0) return;
        float w = width(s, (float) size, font, (float) spacing); if (w > room) { size *= room / w; w = (float) room; }
        double c = Math.cos(angle), n = Math.sin(angle), pen = -w / 2; int[] ex = {0, 1, 1, 0, 1, 0}, ey = {0, 0, 1, 0, 1, 1};
        for (int i = 0; i < s.length(); i++) {
            Letter l = letter(font, s.charAt(i)); if (l == null) continue;
            if (l.w > 0 && wordCount < 700) {
                double k = size / 40, x0 = pen + l.x * size, y0 = -l.y * size;                 // one stored pixel is a fortieth of the letter size
                for (int e = 0; e < 6; e++) {
                    double px = x0 + ex[e] * l.w * k, py = y0 - ey[e] * l.h * k;
                    words.putFloat((float) (x + px * c - py * n)).putFloat((float) (y + px * n + py * c)).putFloat((l.u + ex[e] * l.w) / 1024f).putFloat((l.v + ey[e] * l.h) / 512f).putFloat(r).putFloat(g).putFloat(b).putFloat((float) alpha).putFloat((float) (size / 160 * scale));
                }
                wordCount++;
            }
            pen += (l.advance + spacing) * size;
        }
    }

    void flushWords(double hx, double hy) {
        if (wordCount == 0) return;
        words.flip(); glBindBuffer(GL_ARRAY_BUFFER, wordBuffer); glBufferData(GL_ARRAY_BUFFER, words.limit(), words, GL_DYNAMIC_DRAW);
        text.use().set("uHalf", hx, hy).map("uMap", 0); bind(0, "letters.png"); glBindVertexArray(wordArray); glDrawArrays(GL_TRIANGLES, 0, wordCount * 6); glBindVertexArray(0); words.clear(); wordCount = 0;
    }
}
