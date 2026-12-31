package com.chandra.prithvi;

/** Where the sunlight on the Moon comes from (after Meeus, Astronomical Algorithms, the largest terms only: better than a tenth of a degree). */
final class ChandraSky {
    private ChandraSky() { }

    private static final double RAD = Math.PI / 180, TILT = 1.543 * RAD;
    /** Multiples of the Moon's distance from the Sun, of the Sun's and the Moon's own unevenness and of the Moon's height over the ecliptic; then the size in millionths of a degree. */
    private static final int[] LONG = {0, 0, 1, 0, 6288774, 2, 0, -1, 0, 1274027, 2, 0, 0, 0, 658314, 0, 0, 2, 0, 213618, 0, 1, 0, 0, -185116, 0, 0, 0, 2, -114332, 2, 0, -2, 0, 58793, 2, -1, -1, 0, 57066, 2, 0, 1, 0, 53322, 2, -1, 0, 0, 45758, 0, 1, -1, 0, -40923, 1, 0, 0, 0, -34720, 0, 1, 1, 0, -30383, 2, 0, 0, -2, 15327, 0, 0, 1, 2, -12528, 0, 0, 1, -2, 10980, 4, 0, -1, 0, 10675, 0, 0, 3, 0, 10034};
    private static final int[] HIGH = {0, 0, 0, 1, 5128122, 0, 0, 1, 1, 280602, 0, 0, 1, -1, 277693, 2, 0, 0, -1, 173237, 2, 0, -1, 1, 55413, 2, 0, -1, -1, 46271, 2, 0, 0, 1, 32573, 0, 0, 2, 1, 17198};
    private static final int[] FAR = {0, 0, 1, 0, -20905355, 2, 0, -1, 0, -3699111, 2, 0, 0, 0, -2955968, 0, 0, 2, 0, -569925};

    private static double sum(int[] t, double d, double m, double n, double f, boolean cos) { double s = 0; for (int i = 0; i < t.length; i += 5) { double a = (t[i] * d + t[i + 1] * m + t[i + 2] * n + t[i + 3] * f) * RAD; s += t[i + 4] * (cos ? Math.cos(a) : Math.sin(a)); } return s; }

    /** The direction to the Sun as someone on the Earth sees the Moon with its north up: to the right, up, and towards the eye. */
    static double[] sun(long utc) {
        double t = (utc / 86400000. + 2440587.5 + 70 / 86400. - 2451545) / 36525, l = 218.3164477 + 481267.88123421 * t, d = 297.8501921 + 445267.1114034 * t, m = 357.5291092 + 35999.0502909 * t, n = 134.9633964 + 477198.8675055 * t, f = 93.2720950 + 483202.0175233 * t, node = (125.0445479 - 1934.1362891 * t) * RAD;
        double lon = (l + sum(LONG, d, m, n, f, false) / 1e6) * RAD, lat = sum(HIGH, d, m, n, f, false) / 1e6 * RAD, r = 385000.56 + sum(FAR, d, m, n, f, true) / 1000;
        double s = (280.46646 + 36000.76983 * t + 1.9146 * Math.sin(m * RAD) + .02 * Math.sin(2 * m * RAD)) * RAD, a = 149597870.7 * (1.000140 - .016708 * Math.cos(m * RAD));
        double[] moon = {Math.cos(lat) * Math.cos(lon) * r, Math.cos(lat) * Math.sin(lon) * r, Math.sin(lat) * r}, sun = {Math.cos(s) * a - moon[0], Math.sin(s) * a - moon[1], -moon[2]}, eye = unit(new double[]{-moon[0], -moon[1], -moon[2]});
        double[] pole = {-Math.sin(TILT) * Math.sin(node), Math.sin(TILT) * Math.cos(node), Math.cos(TILT)}, up; double k = dot(pole, eye); up = unit(new double[]{pole[0] - k * eye[0], pole[1] - k * eye[1], pole[2] - k * eye[2]});      // the Moon stands nearly upright on the path of the Earth
        double[] right = {up[1] * eye[2] - up[2] * eye[1], up[2] * eye[0] - up[0] * eye[2], up[0] * eye[1] - up[1] * eye[0]}; sun = unit(sun); return new double[]{dot(sun, right), dot(sun, up), dot(sun, eye)};
    }

    /** From 0 to 360 degrees: 0 new, 90 first quarter, 180 full, 270 last quarter. */
    static double phase(double[] sun) { double a = Math.toDegrees(Math.atan2(Math.hypot(sun[0], sun[1]), -sun[2])); return sun[0] >= 0 ? a : 360 - a; }

    static double dot(double[] a, double[] b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }

    static double[] unit(double[] a) { double l = Math.sqrt(dot(a, a)); return new double[]{a[0] / l, a[1] / l, a[2] / l}; }
}
