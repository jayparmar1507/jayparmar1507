package com.chandra.prithvi;

import android.view.SurfaceHolder;
import androidx.wear.watchface.Renderer;
import androidx.wear.watchface.WatchState;
import androidx.wear.watchface.style.CurrentUserStyleRepository;
import java.io.IOException;

/** Chandra: the real Moon, lit as it is today. */
public final class ChandraFace extends SkyFace {
    @Override String face() { return "chandra"; }

    @Override double hole() { return 0; }

    @Override double date() { return -120; }

    @Override Painter painter(SurfaceHolder holder, CurrentUserStyleRepository style, WatchState state, Spare.Diary diary) throws Renderer.GlesRenderer.GlesException { return new Hand(this, holder, style, state, diary); }

    static final class Hand extends Painter {
        Hand(SkyFace context, SurfaceHolder holder, CurrentUserStyleRepository style, WatchState state, Spare.Diary diary) throws Renderer.GlesRenderer.GlesException { super(context, holder, style, state, diary); }

        @Override public Kit kit(Kit.Files files) throws IOException { return new ChandraKit(files); }
    }
}
