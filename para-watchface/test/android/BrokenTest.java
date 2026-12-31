package com.para.silver;
import org.junit.*;import org.junit.runner.RunWith;import org.robolectric.annotation.*;
/** Graphics that do not work: the outlines stay, with the reason. */
@RunWith(RealTest.Runner.class) @Config(sdk=33,qualifiers="w225dp-h225dp-round-watch-xhdpi",shadows={RealTest.Up.class,RealTest.Valid.class}) @GraphicsMode(GraphicsMode.Mode.NATIVE) public class BrokenTest{
 @Test public void programs()throws Exception{ RealTest.broken("shader"); }
 @Test public void drawingIntoPictures()throws Exception{ RealTest.broken("frames"); }
 /** the chip says nothing, but the silver stays black */
 @Test public void blackSilver()throws Exception{ RealTest.broken("black"); }
}
