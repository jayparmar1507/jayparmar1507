package com.thunder.hammer;

import java.io.DataInputStream;
import java.io.EOFException;
import java.io.IOException;
import java.io.InputStream;
import java.util.ArrayDeque;

/**
 * The film of the hammer: pictures in a row, read and unpacked on a thread of their own, a few ahead of the one on the glass. The first ones always lie ready, so it starts the moment the glass is touched.
 * If the watch is too slow for a while, pictures are left out and the film keeps its time. If it cannot be read at all, the face goes on without it.
 * The file: the number of pictures, then the length of each in bytes, four bytes a number with the highest first, then the pictures.
 */
final class Film {
    private static final int AHEAD = 12;

    static final class Shot { final int n; final Kit.Picture picture; Shot(int n, Kit.Picture picture) { this.n = n; this.picture = picture; } }

    private final Kit.Files files; private final String name; private final ArrayDeque<Shot> ready = new ArrayDeque<Shot>(); private final ArrayDeque<Kit.Picture> old = new ArrayDeque<Kit.Picture>();
    private int next, least, turn, count = Integer.MAX_VALUE; private boolean open = true; /** What went wrong, if anything did. */ private String why;

    Film(Kit.Files files, String name) { this.files = files; this.name = name; Thread t = new Thread("the film") { @Override public void run() { work(); } }; t.setDaemon(true); t.start(); }

    private void work() {
        InputStream in = null; int at = 0; int[] long_ = null; byte[] b = new byte[1 << 16];
        try {
            Kit.Decoder d = files.decoder();
            while (true) {
                int want, mine; Kit.Picture p; synchronized (this) { while (open && (next >= count || ready.size() >= AHEAD)) wait(); if (!open) return; want = next = Math.max(next, Math.min(least, count - 1)); mine = turn; p = old.poll(); }
                if (in == null || at > want) { if (in != null) in.close(); in = files.open(name); at = 0; DataInputStream s = new DataInputStream(in); int n = s.readInt(); if (n < 1 || n > 100000) throw new IOException("the film has " + n + " pictures"); byte[] l = new byte[4 * n]; s.readFully(l); long_ = new int[n]; for (int i = 0; i < n; i++) long_[i] = (l[4 * i] & 255) << 24 | (l[4 * i + 1] & 255) << 16 | (l[4 * i + 2] & 255) << 8 | l[4 * i + 3] & 255; synchronized (this) { count = n; } if (want >= n) { synchronized (this) { if (mine == turn) next = n; } continue; } }
                long over = 0; while (at < want) over += long_[at++]; while (over > 0) { long k = in.skip(over); if (k <= 0) { if (in.read() < 0) throw new EOFException("the film is cut short"); k = 1; } over -= k; }
                int n = long_[at++]; if (b.length < n) b = new byte[n + n / 4]; for (int i = 0, k; i < n; i += k) if ((k = in.read(b, i, n - i)) <= 0) throw new EOFException("the film is cut short");
                p = d.read(b, n, p); synchronized (this) { if (mine == turn) { ready.add(new Shot(want, p)); next = want + 1; } else old.push(p); notifyAll(); }
            }
        } catch (InterruptedException e) { /* the end */ } catch (Throwable e) { synchronized (this) { why = e.getClass().getSimpleName() + ": " + e.getMessage(); ready.clear(); old.clear(); notifyAll(); } } finally { try { if (in != null) in.close(); } catch (IOException e) { /* nothing is lost by that */ } }
    }

    /** True when the picture with this number, or a later one, lies ready. */
    synchronized boolean has(int n) { return !ready.isEmpty() && ready.peekLast().n >= n; }

    /** The newest picture that is not later than number n, or null if there is none that has not been shown. It must be given back. */
    synchronized Shot take(int n) { least = n; Shot s = null; while (!ready.isEmpty() && ready.peek().n <= n) { if (s != null) old.push(s.picture); s = ready.poll(); } notifyAll(); return s; }

    synchronized void back(Shot s) { if (why == null && old.size() <= AHEAD) old.push(s.picture); }

    /** Goes on from another picture. */
    synchronized void jump(int n) { turn++; next = least = n; for (Shot s : ready) old.push(s.picture); ready.clear(); notifyAll(); }

    synchronized String why() { return why; }

    synchronized void close() { open = false; ready.clear(); old.clear(); notifyAll(); }

    /** For tests: waits until picture n lies ready, at most so many seconds. */
    synchronized boolean await(int n, double seconds) { long end = System.nanoTime() + (long) (seconds * 1e9); try { while (why == null && (ready.isEmpty() || ready.peekLast().n < n) && ready.size() < AHEAD && System.nanoTime() < end) wait(20); } catch (InterruptedException e) { Thread.currentThread().interrupt(); } return !ready.isEmpty(); }
}
