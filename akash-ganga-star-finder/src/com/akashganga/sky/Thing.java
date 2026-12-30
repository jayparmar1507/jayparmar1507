package com.akashganga.sky;

/** Something in the sky the watch can find. */
final class Thing {
    static final int STAR = 0, PLANET = 1, MOON = 2, SUN = 3, GALAXY = 4;
    String name, indian = "", home = "", about = "", picture;
    int kind, figure = -1, planet = -1;
    double magnitude, colour, lightYears, distance;
    /** J2000 equator direction, direction now (east, north, up) and direction of the sunlight falling on it. */
    double[] fixed, now = {0, 0, -1}, light = {0, 0, 1};
    float size = 1.7f;

    double altitude() { return Math.asin(Astro.clamp(now[2], -1, 1)) / Astro.RAD; }
}
