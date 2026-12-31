package com.chandra.prithvi;

/** Hours, minutes and seconds as angles, clockwise from the top. */
final class Hands {
    private Hands() { }

    static final long DAY = 86400000L;

    static double hour(long local) { return Math.floorMod(local, DAY) % 43200000 / 43200000. * 2 * Math.PI; }

    static double minute(long local) { return Math.floorMod(local, DAY) % 3600000 / 3600000. * 2 * Math.PI; }

    static double second(long local) { return Math.floorMod(local, DAY) % 60000 / 60000. * 2 * Math.PI; }

    static int day(long local) { return java.time.LocalDate.ofEpochDay(Math.floorDiv(local, DAY)).getDayOfMonth(); }
}
