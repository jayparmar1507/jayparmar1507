package com.akashganga.sky;

import android.content.res.AssetManager;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.opengl.GLES20;
import android.opengl.GLUtils;
import java.io.IOException;
import java.io.InputStream;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;

/** The app's own files. Pictures are unpacked beside the drawing, so nothing stutters when a planet steps forward for the first time. */
final class Album implements Catalog.Files, Gfx.Pictures {
    private final AssetManager assets; private final Map<String, Bitmap> decoded = new HashMap<String, Bitmap>(); private final Set<String> taken = new HashSet<String>(); private String busy = "";

    Album(AssetManager assets) { this.assets = assets; }

    @Override public InputStream open(String name) throws IOException { return assets.open(name); }

    /** The dial first, because it is wanted first. */
    void unpack() {
        Thread t = new Thread("pictures") { @Override public void run() { for (String[] set : new String[][]{Dial.SHEETS, Gfx.FIRST, Gfx.ALL}) for (String f : set) unpack(f); } }; t.start();
    }

    private void unpack(String f) {
        synchronized (decoded) { if (taken.contains(f) || decoded.containsKey(f)) return; busy = f; } Bitmap b = null;
        try { b = decode(f); } catch (IOException | OutOfMemoryError e) { /* tried again when it is needed */ }
        synchronized (decoded) { busy = ""; if (b != null) decoded.put(f, b); decoded.notifyAll(); }
    }

    @Override public boolean ready(String file) { synchronized (decoded) { return decoded.containsKey(file); } }

    /** Pictures of the dial come with their edges already weighed by how clear they are; maps and letters keep their numbers untouched. */
    Bitmap decode(String file) throws IOException {
        BitmapFactory.Options o = new BitmapFactory.Options(); o.inPremultiplied = file.startsWith("dial"); o.inScaled = false; o.inPreferredConfig = Bitmap.Config.ARGB_8888; InputStream in = open(file);
        try { Bitmap b = BitmapFactory.decodeStream(in, null, o); if (b == null) throw new IOException(file); return b; } finally { in.close(); }
    }

    @Override public void upload(String file) throws IOException {
        Bitmap b; synchronized (decoded) { try { while (busy.equals(file)) decoded.wait(4000); } catch (InterruptedException e) { Thread.currentThread().interrupt(); } b = decoded.remove(file); taken.add(file); }
        if (b == null) b = decode(file); GLUtils.texImage2D(GLES20.GL_TEXTURE_2D, 0, b, 0); b.recycle();
    }
}
