package com.chandra.prithvi;

import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;

/** What a face needs before it can draw: made once, used by the face on the wrist and by its picture in the list of faces. The constructor reads the files and touches no graphics. */
interface Kit {
    /** On the drawing context: programs, textures, buffers. */
    void load();

    /** A drawing of its own that uses this kit. */
    Stage stage();

    interface Files { InputStream open(String name) throws IOException; /** Any picture format that Android reads; four bytes a point, red green blue alpha, not multiplied, the top row first. */ Picture picture(String name) throws IOException; }

    final class Picture { final int w, h; final ByteBuffer rgba; Picture(int w, int h, ByteBuffer rgba) { this.w = w; this.h = h; this.rgba = rgba; } }
}
