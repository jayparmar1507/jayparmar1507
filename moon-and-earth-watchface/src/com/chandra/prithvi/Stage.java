package com.chandra.prithvi;

/** One face, as the library's side sees it. Everything here is called on the thread that draws, with the drawing context current, except touch, which comes on that same thread between two pictures. Every picture ends on framebuffer 0. */
interface Stage {
    /** What belongs to this drawing context alone: vertex arrays and framebuffers. */
    void attach();

    void size(int w, int h);

    /** The wrist comes up: the opening movement starts. */
    void wake();

    /** The live picture. dt: seconds since the last one. utc: milliseconds since 1970. local: the same plus the offset of the time zone. right, top: how far those sides of the watch are down against the way it was held, in degrees, at most 22. */
    void draw(double dt, long utc, long local, double right, double top);

    /** The always-on picture, once a minute. */
    void ambient(long utc, long local);

    /** One complete picture for the list of faces. */
    void still(long utc, long local, boolean dim);

    /** A finger was lifted, in pixels from the top left. */
    void touch(double x, double y);

    /** Something moves fast, so sixty pictures a second are worth their price. */
    boolean busy();
}
