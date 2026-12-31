package com.chandra.prithvi;

import android.view.SurfaceHolder;
import androidx.wear.watchface.Renderer;
import androidx.wear.watchface.WatchState;
import androidx.wear.watchface.style.CurrentUserStyleRepository;
import java.io.IOException;

/** Prithvi: the Earth over the mountains of the Moon. */
public final class PrithviFace extends SkyFace {
    @Override String face() { return "prithvi"; }

    @Override double hole() { return 62; }

    @Override double date() { return 152; }

    @Override Painter painter(SurfaceHolder holder, CurrentUserStyleRepository style, WatchState state, Spare.Diary diary) throws Renderer.GlesRenderer.GlesException { return new Hand(this, holder, style, state, diary); }

    static final class Hand extends Painter {
        Hand(SkyFace context, SurfaceHolder holder, CurrentUserStyleRepository style, WatchState state, Spare.Diary diary) throws Renderer.GlesRenderer.GlesException { super(context, holder, style, state, diary); }

        @Override public Kit kit(Kit.Files files) throws IOException { return new PrithviKit(files); }
    }
}
