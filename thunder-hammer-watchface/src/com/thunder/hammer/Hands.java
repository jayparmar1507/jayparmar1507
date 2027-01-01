package com.thunder.hammer;

import java.time.LocalDate;

/** Hours, minutes and seconds as angles, clockwise from the top; the date and the time as words. */
final class Hands {
    private Hands() { }

    static final long DAY = 86400000L;
    private static final String DAYS = "MONTUEWEDTHUFRISATSUN", MONTHS = "JANFEBMARAPRMAYJUNJULAUGSEPOCTNOVDEC";

    static double hour(long local) { return Math.floorMod(local, DAY) % 43200000 / 43200000. * 2 * Math.PI; }

    static double minute(long local) { return Math.floorMod(local, DAY) % 3600000 / 3600000. * 2 * Math.PI; }

    static double second(long local) { return Math.floorMod(local, DAY) % 60000 / 60000. * 2 * Math.PI; }

    /** FRI 1 JAN */
    static String date(long local) { LocalDate d = LocalDate.ofEpochDay(Math.floorDiv(local, DAY)); int w = d.getDayOfWeek().getValue() * 3, m = d.getMonthValue() * 3; return DAYS.substring(w - 3, w) + " " + d.getDayOfMonth() + " " + MONTHS.substring(m - 3, m); }

    /** 9:41 or 21:41 */
    static String clock(long local, boolean whole) { int m = (int) (Math.floorMod(local, DAY) / 60000), h = m / 60; if (!whole) h = (h + 11) % 12 + 1; m %= 60; return (whole && h < 10 ? "0" : "") + h + ":" + (m < 10 ? "0" : "") + m; }
}
