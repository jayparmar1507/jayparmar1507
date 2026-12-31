package com.para.silver;

import static android.opengl.GLES30.*;

import java.nio.ByteBuffer;
import java.util.HashMap;
import java.util.Map;

/** Thin layer over the graphics chip. Drawing is done on one thread; programs and pictures may be made on another that shares them. */
final class Gfx {
    private Gfx() { }

    static final class Program {
        final int id; private final Map<String, Integer> at = new HashMap<String, Integer>();
        Program(int id) { this.id = id; }
        int of(String n) { Integer i = at.get(n); if (i == null) { i = glGetUniformLocation(id, n); at.put(n, i); } return i; }
        Program use() { glUseProgram(id); return this; }
        Program set(String n, double v) { glUniform1f(of(n), (float) v); return this; }
        Program set(String n, double x, double y) { glUniform2f(of(n), (float) x, (float) y); return this; }
        Program three(String n, double x, double y, double z) { glUniform3f(of(n), (float) x, (float) y, (float) z); return this; }
        Program whole(String n, int v) { glUniform1i(of(n), v); return this; }
        Program floats(String n, float[] v) { glUniform1fv(of(n), v.length, v, 0); return this; }
        Program many(String n, int size, float[] v) { if (size == 3) glUniform3fv(of(n), v.length / 3, v, 0); else glUniform4fv(of(n), v.length / 4, v, 0); return this; }
        Program rows(String n, double[] m) { float[] f = new float[9]; for (int i = 0; i < 9; i++) f[i] = (float) m[i]; glUniformMatrix3fv(of(n), 1, true, f, 0); return this; }
        Program map(String n, int unit, int texture) { glActiveTexture(GL_TEXTURE0 + unit); glBindTexture(GL_TEXTURE_2D, texture); glUniform1i(of(n), unit); return this; }
    }

    static Program program(String vertex, String fragment) {
        int p = glCreateProgram(), v = shader(GL_VERTEX_SHADER, vertex), f = shader(GL_FRAGMENT_SHADER, fragment); int[] ok = new int[1]; glAttachShader(p, v); glAttachShader(p, f); glLinkProgram(p); glGetProgramiv(p, GL_LINK_STATUS, ok, 0);
        if (ok[0] == 0) throw new IllegalStateException("link: " + glGetProgramInfoLog(p)); glDeleteShader(v); glDeleteShader(f); return new Program(p);
    }

    private static int shader(int type, String source) {
        int s = glCreateShader(type); int[] ok = new int[1]; glShaderSource(s, source); glCompileShader(s); glGetShaderiv(s, GL_COMPILE_STATUS, ok, 0); if (ok[0] == 0) throw new IllegalStateException("shader: " + glGetShaderInfoLog(s)); return s;
    }

    static int texture(int least, int most) {
        int[] t = new int[1]; glGenTextures(1, t, 0); glBindTexture(GL_TEXTURE_2D, t[0]); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, least); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, most); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE); return t[0];
    }

    static int buffer() { int[] b = new int[1]; glGenBuffers(1, b, 0); return b[0]; }

    static void fill(int buffer, ByteBuffer data, int use) { glBindBuffer(GL_ARRAY_BUFFER, buffer); glBufferData(GL_ARRAY_BUFFER, data.remaining(), data, use); }

    /** One row of numbers for each point. Belongs to the drawing context that made it. */
    static int array(int buffer, int size) { int[] a = new int[1]; glGenVertexArrays(1, a, 0); glBindVertexArray(a[0]); glBindBuffer(GL_ARRAY_BUFFER, buffer); glEnableVertexAttribArray(0); glVertexAttribPointer(0, size, GL_FLOAT, false, size * 4, 0); glBindVertexArray(0); return a[0]; }

    static int nothing() { int[] a = new int[1]; glGenVertexArrays(1, a, 0); return a[0]; }

    /** A picture that can be drawn into. */
    static final class Sheet {
        final int texture, w, h; private final int frame;
        /** Fine: numbers with 16 bits that may be negative or large; otherwise plain colours. */
        Sheet(int w, int h, boolean fine, boolean steps) {
            this.w = w; this.h = h; texture = Gfx.texture(steps ? GL_LINEAR_MIPMAP_LINEAR : GL_LINEAR, GL_LINEAR); glTexImage2D(GL_TEXTURE_2D, 0, fine ? GL_RGBA16F : GL_RGBA8, w, h, 0, GL_RGBA, fine ? GL_HALF_FLOAT : GL_UNSIGNED_BYTE, null);
            int[] f = new int[1]; glGenFramebuffers(1, f, 0); frame = f[0]; glBindFramebuffer(GL_FRAMEBUFFER, frame); glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, texture, 0); int ok = glCheckFramebufferStatus(GL_FRAMEBUFFER); if (ok != GL_FRAMEBUFFER_COMPLETE) throw new IllegalStateException("graphics cannot draw into " + (fine ? "fine" : "plain") + " pictures " + Integer.toHexString(ok)); if (steps) glGenerateMipmap(GL_TEXTURE_2D);
        }
        void begin() { glBindFramebuffer(GL_FRAMEBUFFER, frame); glViewport(0, 0, w, h); }
        void begin(float[] empty) { begin(); glClearBufferfv(GL_COLOR, 0, empty, 0); }
        void free() { glDeleteFramebuffers(1, new int[]{frame}, 0); glDeleteTextures(1, new int[]{texture}, 0); }
    }
}
