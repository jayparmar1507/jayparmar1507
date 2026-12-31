package com.akashganga.sky;

import android.content.Context;
import android.os.VibrationEffect;
import android.os.Vibrator;

/** A light touch on the wrist when something steps forward. */
final class Buzz implements Finder.Touch {
    private final Vibrator v;

    Buzz(Context c) { v = (Vibrator) c.getSystemService(Context.VIBRATOR_SERVICE); }

    @Override public void tick(boolean strong) {
        if (v == null || !v.hasVibrator()) return;
        try { v.vibrate(VibrationEffect.createPredefined(strong ? VibrationEffect.EFFECT_CLICK : VibrationEffect.EFFECT_TICK)); } catch (RuntimeException e) { /* a watch without this small buzz still works */ }
    }
}
