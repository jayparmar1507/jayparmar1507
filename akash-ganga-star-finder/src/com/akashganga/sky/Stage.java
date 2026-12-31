package com.akashganga.sky;

/** Runs the show: the watch is there, a star is found and the watch fades away, and after a while the watch comes back. */
final class Stage {
    static final int WATCH = 0, LEAVING = 1, SKY = 2, ARRIVING = 3;
    static final double AWAY = 1.5, HOME = 2.1, QUICK = 1.35, SHUT = .8;
    int state = WATCH;
    /** How far the leaving or arriving has come, 0 to 1. */
    double step = 1;
    /** Seconds: before the watch first looks for a star, the aim must rest on it, a star stays, an empty sky stays. */
    double quiet = 1.8, calm = 1.0, hold = 8.5, limit = 7;
    /** False for a still picture of the face, or when the watch has no compass. */
    boolean live = true;
    /** The app opens the sky by itself after this many seconds; the face waits for a star. */
    double auto = -1;
    /** False while pictures are still being made ready, so nothing starts to move before it can move smoothly. */
    boolean ready = true;
    /** Set by the top button: the clock stays until the next touch or the next time the screen lights up. */
    boolean still; private double span = HOME;
    private double shown, idle, raised; private double[] rest; private double due = -1; private boolean wanted;

    /** The screen has just lit up, or the app was opened: the watch is there at once. */
    void wake(Finder f) { state = WATCH; step = 1; shown = 0; idle = 0; raised = 0; rest = null; wanted = false; still = false; due = auto; f.clear(); }

    /** A touch while the watch shows opens the sky. False when the sky is open already and the touch means something else. */
    boolean tap() { still = false; if (state == WATCH) { rest = null; go(LEAVING); return true; } if (state == ARRIVING) wanted = true; idle = 0; return state != SKY; }

    /** The top button: back to the watch from wherever the show is, a little quicker than by itself. */
    void clock(Finder f, double[] aim) { still = true; wanted = false; due = -1; if (state == SKY || state == LEAVING) { double from = state == LEAVING ? 1 - step : 0; span = QUICK; f.homeTime = QUICK * SHUT; go(ARRIVING); step = from * SHUT; rest = aim; f.release(); } }

    void open() { if (state != SKY) tap(); else idle = 0; }

    private void go(int s) { state = s; step = 0; idle = 0; }

    /** 0 the watch stands over its own galaxy, 1 the open sky. */
    double sky() { return state == WATCH ? 0 : state == SKY ? 1 : state == LEAVING ? step : 1 - Astro.clamp(step / SHUT, 0, 1); }

    boolean dial() { return state != SKY; }

    void step(double dt, Finder f, double[] view, boolean up) {
        double[] aim = {view[6], view[7], view[8]}; raised = up ? raised + dt : 0;
        if (state == WATCH) {
            shown += dt; if (due >= 0 && shown >= due && (ready || shown > 2.5)) { due = -1; wanted = true; } if (rest != null && Finder.apart(aim, rest) > 12) rest = null; boolean able = live && !still && rest == null && shown > (up ? .5 : quiet);
            f.search = able; f.settle = up ? .7 : calm; f.home = true;
            if (f.focus != null || wanted || (able && raised > .9)) { wanted = false; go(LEAVING); }
        } else if (state == LEAVING) { step += dt / AWAY; f.search = live && step > .55; f.settle = .5; if (step >= 1) go(SKY); }
        else if (state == SKY) {
            f.search = live; f.settle = Finder.SETTLE; f.home = false;
            if (f.focus != null && !f.leaving) { idle = 0; if (f.sinceLock > hold) back(f, aim); } else if (f.guide != null) idle = 0; else { idle += dt * (f.restless() ? .35 : 1); if (idle > limit) back(f, aim); }
        } else { step += dt / span; f.search = false; if (step >= 1) { state = WATCH; step = 1; shown = 0; if (f.focus != null) f.clear(); } }
    }

    private void back(Finder f, double[] aim) { span = HOME; f.homeTime = HOME * SHUT; go(ARRIVING); rest = aim; f.release(); }
}
