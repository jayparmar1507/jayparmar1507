package com.akashganga.sky;

import android.Manifest;
import android.content.Context;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.location.Location;
import android.location.LocationListener;
import android.location.LocationManager;
import android.os.Build;
import android.os.Bundle;
import android.os.Looper;
import android.os.UserManager;
import java.util.List;
import java.util.TimeZone;

/** Where the watch is. GPS when allowed; until then the last place it knew, or the middle of its time zone. Nothing leaves the watch. */
final class Place implements LocationListener {
    interface Moved { void moved(double latitude, double longitude, double altitude, boolean measured); }

    private final Context context; private final Moved moved; private final LocationManager manager; private SharedPreferences saved; private Location best;

    Place(Context context, Moved moved) { this.context = context; this.moved = moved; manager = (LocationManager) context.getSystemService(Context.LOCATION_SERVICE); }

    /** What was remembered; nothing before the watch is unlocked for the first time after it was switched on. */
    private SharedPreferences saved() {
        if (saved == null) { UserManager u = (UserManager) context.getSystemService(Context.USER_SERVICE); if (u != null && !u.isUserUnlocked()) return null; saved = context.getSharedPreferences("place", Context.MODE_PRIVATE); } return saved;
    }

    /** Whether the face has already asked to be told the place. */
    boolean offered() { SharedPreferences s = saved(); return s == null || s.getBoolean("offered", false); }

    void offer() { SharedPreferences s = saved(); if (s != null) s.edit().putBoolean("offered", true).apply(); }

    /** True when the place was last measured more than two hours ago, or in another time zone. */
    boolean old() { SharedPreferences s = saved(); return s != null && (!s.contains("lat") || !TimeZone.getDefault().getID().equals(s.getString("zone", "")) || Math.abs(System.currentTimeMillis() - s.getLong("when", 0)) > 7200000L); }

    boolean allowed() { return context.checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED || context.checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED; }

    /** A first position straight away, so the sky is there at once. After a flight the time zone tells that the old place is out of date. */
    void guess(List<String[]> zones) {
        String zone = TimeZone.getDefault().getID(); SharedPreferences saved = saved(); if (saved != null && saved.contains("lat") && zone.equals(saved.getString("zone", ""))) { moved.moved(saved.getFloat("lat", 0), saved.getFloat("lon", 0), 0, true); return; }
        double[] p = middle(zones, zone, TimeZone.getDefault().getRawOffset()); moved.moved(p[0], p[1], 0, false);
    }

    static double[] middle(List<String[]> zones, String zone, int offset) {
        for (String[] z : zones) if (z[0].equals(zone)) return new double[]{Double.parseDouble(z[1]), Double.parseDouble(z[2])};
        return new double[]{20, offset / 3600000.0 * 15};
    }

    void start() {
        if (manager == null || !allowed()) return; best = null;
        String[] sources = {Build.VERSION.SDK_INT >= 31 ? LocationManager.FUSED_PROVIDER : LocationManager.PASSIVE_PROVIDER, LocationManager.NETWORK_PROVIDER, LocationManager.GPS_PROVIDER};
        for (String s : sources) try { if (!manager.getAllProviders().contains(s)) continue; Location l = manager.getLastKnownLocation(s); if (l != null) onLocationChanged(l); manager.requestLocationUpdates(s, 20000, 500, this, Looper.getMainLooper()); } catch (RuntimeException e) { /* this source is not offered to the app; the others are tried */ }
    }

    void stop() { if (manager != null) manager.removeUpdates(this); }

    @Override public void onLocationChanged(Location l) {
        if (best != null && l.getTime() < best.getTime() - 60000) return; best = l;
        SharedPreferences saved = saved(); if (saved != null) saved.edit().putLong("when", System.currentTimeMillis()).putFloat("lat", (float) l.getLatitude()).putFloat("lon", (float) l.getLongitude()).putString("zone", TimeZone.getDefault().getID()).apply(); moved.moved(l.getLatitude(), l.getLongitude(), l.getAltitude(), true);
    }

    @Override public void onProviderEnabled(String p) { }
    @Override public void onProviderDisabled(String p) { }
    @Override public void onStatusChanged(String p, int s, Bundle b) { }
}
