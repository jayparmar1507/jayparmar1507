package com.akashganga.sky;

/** Where everything is in the sky. Directions are unit vectors; "world" means east, north, up at the observer. */
final class Astro {
    static final double RAD = Math.PI / 180;
    static final int MERCURY = 0, VENUS = 1, EARTH = 2, MARS = 3, JUPITER = 4, SATURN = 5, URANUS = 6, NEPTUNE = 7;
    /** J2000 equator to galactic coordinates, row by row. */
    static final double[] TO_GALAXY = {-.0548755604, -.8734370902, -.4838350155, .4941094279, -.4448296300, .7469822445, -.8676661490, -.1980763734, .4559837762};
    private static final double OBLIQUITY = 23.43928 * RAD, SIN_E = Math.sin(OBLIQUITY), COS_E = Math.cos(OBLIQUITY);

    // Mean orbits and their change per century (JPL, valid 1800 to 2050): a, e, inclination, mean longitude, perihelion, node
    private static final double[][] ORBIT = {
        {.38709927, .20563593, 7.00497902, 252.25032350, 77.45779628, 48.33076593}, {.72333566, .00677672, 3.39467605, 181.97909950, 131.60246718, 76.67984255},
        {1.00000261, .01671123, -.00001531, 100.46457166, 102.93768193, 0}, {1.52371034, .09339410, 1.84969142, -4.55343205, -23.94362959, 49.55953891},
        {5.20288700, .04838624, 1.30439695, 34.39644051, 14.72847983, 100.47390909}, {9.53667594, .05386179, 2.48599187, 49.95424423, 92.59887831, 113.66242448},
        {19.18916464, .04725744, .77263783, 313.23810451, 170.95427630, 74.01692503}, {30.06992276, .00859048, 1.77004347, -55.12002969, 44.96476227, 131.78422574}};
    private static final double[][] CHANGE = {
        {.00000037, .00001906, -.00594749, 149472.67411175, .16047689, -.12534081}, {.00000390, -.00004107, -.00078890, 58517.81538729, .00268329, -.27769418},
        {.00000562, -.00004392, -.01294668, 35999.37244981, .32327364, 0}, {.00001847, .00007882, -.00813131, 19140.30268499, .44441088, -.29257343},
        {-.00011607, -.00013253, -.00183714, 3034.74612775, .21252668, .20469106}, {-.00125060, -.00050991, .00193609, 1222.49362201, -.41897216, -.28867794},
        {-.00196176, -.00004397, -.00242939, 428.48202785, .40805281, .04240589}, {.00026291, .00005105, .00035372, 218.45945325, -.32241464, -.00508664}};

    private Astro() {}

    /** Days since noon on 1 January 2000. */
    static double days(long utcMillis) { return utcMillis / 86400000.0 - 10957.5; }

    /** Planet's place round the Sun in astronomical units, J2000 ecliptic. */
    static double[] orbit(int p, double days) {
        double t = days / 36525; double[] o = ORBIT[p], c = CHANGE[p], q = new double[6];
        for (int i = 0; i < 6; i++) q[i] = o[i] + c[i] * t;
        double e = q[1], m = Math.IEEEremainder(q[3] - q[4], 360) * RAD, w = (q[4] - q[5]) * RAD, n = q[5] * RAD, inc = q[2] * RAD, E = m + e * Math.sin(m);
        for (int i = 0; i < 8; i++) E -= (E - e * Math.sin(E) - m) / (1 - e * Math.cos(E));
        double x = q[0] * (Math.cos(E) - e), y = q[0] * Math.sqrt(1 - e * e) * Math.sin(E);
        double cw = Math.cos(w), sw = Math.sin(w), cn = Math.cos(n), sn = Math.sin(n), ci = Math.cos(inc), si = Math.sin(inc);
        return new double[]{(cw * cn - sw * sn * ci) * x + (-sw * cn - cw * sn * ci) * y, (cw * sn + sw * cn * ci) * x + (-sw * sn + cw * cn * ci) * y, sw * si * x + cw * si * y};
    }

    static double[] eclipticToEquator(double[] v) { return new double[]{v[0], COS_E * v[1] - SIN_E * v[2], SIN_E * v[1] + COS_E * v[2]}; }

    /** From the Earth to a planet (astronomical units, J2000 equator), allowing for the time its light travels. */
    static double[] planet(int p, double days) {
        double tt = days + .0008, travel = 0; double[] e = orbit(EARTH, tt), g = null;
        for (int i = 0; i < 3; i++) { double[] v = orbit(p, tt - travel); g = new double[]{v[0] - e[0], v[1] - e[1], v[2] - e[2]}; travel = length(g) * .0057755183; }
        return eclipticToEquator(g);
    }

    static double[] sun(double days) { double[] e = orbit(EARTH, days + .0008); return eclipticToEquator(new double[]{-e[0], -e[1], -e[2]}); }

    /** From the Earth's centre to the Moon in kilometres, J2000 equator (main terms of the lunar theory). */
    static double[] moon(double days) {
        double t = (days + .0008) / 36525, L = 218.3164477 + 481267.88123421 * t, D = (297.8501921 + 445267.1114034 * t) * RAD, M = (357.5291092 + 35999.0502909 * t) * RAD, N = (134.9633964 + 477198.8675055 * t) * RAD, F = (93.2720950 + 483202.0175233 * t) * RAD;
        double lon = L + 6.288774 * Math.sin(N) + 1.274027 * Math.sin(2 * D - N) + .658314 * Math.sin(2 * D) + .213618 * Math.sin(2 * N) - .185116 * Math.sin(M) - .114332 * Math.sin(2 * F) + .058793 * Math.sin(2 * D - 2 * N) + .057066 * Math.sin(2 * D - M - N) + .053322 * Math.sin(2 * D + N) + .045758 * Math.sin(2 * D - M) - .040923 * Math.sin(M - N) - .034720 * Math.sin(D) - .030383 * Math.sin(M + N) + .015327 * Math.sin(2 * D - 2 * F) - .012528 * Math.sin(N + 2 * F) + .010980 * Math.sin(N - 2 * F) + .010675 * Math.sin(4 * D - N) + .010034 * Math.sin(3 * N);
        double lat = 5.128122 * Math.sin(F) + .280602 * Math.sin(N + F) + .277693 * Math.sin(N - F) + .173237 * Math.sin(2 * D - F) + .055413 * Math.sin(2 * D - N + F) + .046271 * Math.sin(2 * D - N - F) + .032573 * Math.sin(2 * D + F) + .017198 * Math.sin(2 * N + F) + .009266 * Math.sin(2 * D + N - F) + .008822 * Math.sin(2 * N - F);
        double r = 385000.56 - 20905.355 * Math.cos(N) - 3699.111 * Math.cos(2 * D - N) - 2955.968 * Math.cos(2 * D) - 569.925 * Math.cos(2 * N) + 48.888 * Math.cos(M) + 246.158 * Math.cos(2 * D - 2 * N) - 152.138 * Math.cos(2 * D - M - N) - 170.733 * Math.cos(2 * D + N) - 204.586 * Math.cos(2 * D - M);
        double a = (lon - 1.396971 * t) * RAD, b = lat * RAD;            // back to the year 2000 frame
        return eclipticToEquator(new double[]{r * Math.cos(b) * Math.cos(a), r * Math.cos(b) * Math.sin(a), r * Math.sin(b)});
    }

    /** Turns J2000 equator directions into east, north, up for this place and moment (row by row). */
    static double[] toWorld(double days, double latitude, double longitude) {
        double t = days / 36525, z1 = (.6406161 * t + .0000839 * t * t) * RAD, z2 = (.6406161 * t + .0003041 * t * t) * RAD, th = (.5567530 * t - .0001185 * t * t) * RAD;
        double c1 = Math.cos(z1), s1 = Math.sin(z1), c2 = Math.cos(z2), s2 = Math.sin(z2), c = Math.cos(th), s = Math.sin(th);
        double[] precession = {c1 * c * c2 - s1 * s2, -s1 * c * c2 - c1 * s2, -s * c2, c1 * c * s2 + s1 * c2, -s1 * c * s2 + c1 * c2, -s * s2, c1 * s, -s1 * s, c};
        double st = Math.IEEEremainder(280.46061837 + 360.98564736629 * days + longitude, 360) * RAD, sl = Math.sin(latitude * RAD), cl = Math.cos(latitude * RAD), cs = Math.cos(st), ss = Math.sin(st);
        return times(new double[]{-ss, cs, 0, -sl * cs, -sl * ss, cl, cl * cs, cl * ss, sl}, precession);
    }

    static double[] times(double[] a, double[] b) {
        double[] o = new double[9];
        for (int i = 0; i < 3; i++) for (int j = 0; j < 3; j++) o[3 * i + j] = a[3 * i] * b[j] + a[3 * i + 1] * b[3 + j] + a[3 * i + 2] * b[6 + j];
        return o;
    }

    static double[] transposed(double[] m) { return new double[]{m[0], m[3], m[6], m[1], m[4], m[7], m[2], m[5], m[8]}; }

    static double[] apply(double[] m, double[] v) {
        return new double[]{m[0] * v[0] + m[1] * v[1] + m[2] * v[2], m[3] * v[0] + m[4] * v[1] + m[5] * v[2], m[6] * v[0] + m[7] * v[1] + m[8] * v[2]};
    }

    static double dot(double[] a, double[] b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }

    static double[] cross(double[] a, double[] b) { return new double[]{a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]}; }

    static double length(double[] v) { return Math.sqrt(dot(v, v)); }

    static double[] unit(double[] v) { double l = Math.max(1e-12, length(v)); return new double[]{v[0] / l, v[1] / l, v[2] / l}; }

    static double clamp(double v, double a, double b) { return v < a ? a : v > b ? b : v; }

    static double smooth(double a, double b, double x) { double t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }

    /** Rotation stored as a quaternion w, x, y, z, made from the rows right, up, back of a view. */
    static double[] rotation(double[] r, double[] u, double[] b) {
        double t = r[0] + u[1] + b[2]; double[] q;
        if (t > 0) { double s = Math.sqrt(t + 1) * 2; q = new double[]{s / 4, (b[1] - u[2]) / s, (r[2] - b[0]) / s, (u[0] - r[1]) / s}; }
        else if (r[0] > u[1] && r[0] > b[2]) { double s = Math.sqrt(1 + r[0] - u[1] - b[2]) * 2; q = new double[]{(b[1] - u[2]) / s, s / 4, (r[1] + u[0]) / s, (r[2] + b[0]) / s}; }
        else if (u[1] > b[2]) { double s = Math.sqrt(1 + u[1] - r[0] - b[2]) * 2; q = new double[]{(r[2] - b[0]) / s, (r[1] + u[0]) / s, s / 4, (u[2] + b[1]) / s}; }
        else { double s = Math.sqrt(1 + b[2] - r[0] - u[1]) * 2; q = new double[]{(u[0] - r[1]) / s, (r[2] + b[0]) / s, (u[2] + b[1]) / s, s / 4}; }
        double n = Math.sqrt(q[0] * q[0] + q[1] * q[1] + q[2] * q[2] + q[3] * q[3]);
        for (int i = 0; i < 4; i++) q[i] /= n;
        return q;
    }

    /** Rows right, up, forward of a stored rotation. */
    static double[] view(double[] q) {
        double w = q[0], x = q[1], y = q[2], z = q[3];
        return new double[]{1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), -2 * (x * z - y * w), -2 * (y * z + x * w), -(1 - 2 * (x * x + y * y))};
    }

    static double[] rotation(double[] view) { return rotation(new double[]{view[0], view[1], view[2]}, new double[]{view[3], view[4], view[5]}, new double[]{-view[6], -view[7], -view[8]}); }

    /** Angle in degrees between two stored rotations. */
    static double between(double[] a, double[] b) { return 2 * Math.acos(Math.min(1, Math.abs(a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3]))) / RAD; }

    static double[] mix(double[] a, double[] b, double t) {
        double d = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3], s = d < 0 ? -1 : 1, k0, k1; d = Math.abs(d);
        if (d > .9995) { k0 = 1 - t; k1 = t; } else { double w = Math.acos(d), n = Math.sin(w); k0 = Math.sin((1 - t) * w) / n; k1 = Math.sin(t * w) / n; }
        double[] q = new double[4]; double n = 0;
        for (int i = 0; i < 4; i++) { q[i] = k0 * a[i] + s * k1 * b[i]; n += q[i] * q[i]; }
        n = Math.sqrt(n); for (int i = 0; i < 4; i++) q[i] /= n;
        return q;
    }
}
