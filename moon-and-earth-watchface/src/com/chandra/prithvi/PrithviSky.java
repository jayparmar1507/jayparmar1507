package com.chandra.prithvi;

/** Where the Sun stands over the Earth, and from which side the Earth is shown. Angles in degrees, east and north positive. */
final class PrithviSky {
    private PrithviSky() { }

    /** The camera stands over this latitude, and the axis of the Earth leans by this much on the dial. */
    static final double NORTH = 17, LEAN = -14;

    /** The place that has the Sun straight above it: latitude, longitude. Good to about a hundredth of a degree for this century. */
    static double[] sun(long utc) {
        double n = utc / 86400000. - 10957.5, g = Math.toRadians(357.528 + .9856003 * n), l = Math.toRadians(280.460 + .9856474 * n + 1.915 * Math.sin(g) + .020 * Math.sin(2 * g)), e = Math.toRadians(23.439 - .0000004 * n);
        return new double[]{Math.toDegrees(Math.asin(Math.sin(e) * Math.sin(l))), wrap(Math.toDegrees(Math.atan2(Math.cos(e) * Math.sin(l), Math.cos(l))) - 280.46062 - 360.98564737 * n)};
    }

    static double wrap(double a) { return a - 360 * Math.floor((a + 180) / 360); }

    /**
     * The longitude in the middle of the picture. The face does not ask for the location, so the time zone says roughly where the wearer is: 15 degrees for each hour.
     * With that place exactly in the middle, the evening would show only a dark ball. So the middle goes along with the wearer by day and stays behind in the evening:
     * never more than about 105 degrees from noon, which leaves more than a third of the disc in sunlight, while the wearer's own place is still on the disc, at night with its lights.
     * Around noon the middle hurries a little, so that the edge of the night is nearly always in the picture.
     * At midnight the shortest way to the sunny side changes from one side to the other: the Earth turns there within ten minutes.
     */
    static double middle(long utc, long local) {
        double sun = sun(utc)[1], d = wrap((local - utc) / 3600000. * 15 - sun), a = d + 26 * Math.sin(Math.toRadians(d)), b = a / Math.pow(1 + Math.pow(Math.abs(a) / 108, 4), .25), e = Math.min(1, (180 - Math.abs(d)) / 1.25); return wrap(sun + b * e * e * (3 - 2 * e));
    }

    /** The clouds are one real picture of the whole Earth, not today's weather. For each time zone from -12 to 14 it is turned so that the land there can be seen. */
    private static final double[] CLEAR = {.398, .359, .336, .422, .375, .375, .336, .266, .242, .055, .062, -.094, -.102, -.148, -.156, -.062, -.141, -.068, -.068, -.203, -.266, -.273, -.359, .445, .398, .359, .336};

    static double clouds(long utc, long local) { return CLEAR[(int) Math.min(Math.max(Math.round((local - utc) / 3600000.) + 12, 0), CLEAR.length - 1)]; }

    /** Turns a direction as the eye sees it (right, up, towards us) into one that is fixed to the Earth (90 east, north, longitude 0). Rows first. */
    static double[] globe(double middle, double north, double lean) {
        double c = Math.cos(Math.toRadians(middle)), s = Math.sin(Math.toRadians(middle)), a = Math.cos(Math.toRadians(north)), b = Math.sin(Math.toRadians(north)), k = Math.cos(Math.toRadians(lean)), l = Math.sin(Math.toRadians(lean));
        double x0 = k, x1 = l, y0 = -l * a, y1 = k * a, y2 = b, z0 = l * b, z1 = -k * b, z2 = a; return new double[]{x0 * c + z0 * s, x1 * c + z1 * s, z2 * s, y0, y1, y2, -x0 * s + z0 * c, -x1 * s + z1 * c, z2 * c};
    }

    static double[] towards(double[] place) { double a = Math.toRadians(place[0]), o = Math.toRadians(place[1]); return new double[]{Math.cos(a) * Math.sin(o), Math.sin(a), Math.cos(a) * Math.cos(o)}; }

    /** The other way round: a direction fixed to the Earth as the eye sees it. */
    static double[] seen(double[] globe, double[] v) { double[] o = new double[3]; for (int i = 0; i < 3; i++) o[i] = globe[i] * v[0] + globe[3 + i] * v[1] + globe[6 + i] * v[2]; return o; }
}
