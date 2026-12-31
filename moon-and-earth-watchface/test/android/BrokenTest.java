package com.chandra.prithvi;
import org.junit.*;import org.junit.runner.RunWith;import org.robolectric.annotation.*;
/** Graphics that do not work: hands and marks stay in plain lines, with the reason. */
@RunWith(RealTest.Runner.class) @Config(sdk=33,qualifiers="w225dp-h225dp-round-watch-xhdpi",shadows={RealTest.Up.class,RealTest.Valid.class}) @GraphicsMode(GraphicsMode.Mode.NATIVE) public class BrokenTest{
 @Test public void programs()throws Exception{ for(Class<? extends SkyFace> f:RealTest.FACES) RealTest.broken(f,"shader"); }
 /** only the Moon is drawn into a picture first */
 @Test public void drawingIntoPictures()throws Exception{ RealTest.broken(ChandraFace.class,"frames"); }
 /** the chip says nothing, but the face stays black */
 @Test public void blackGlass()throws Exception{ for(Class<? extends SkyFace> f:RealTest.FACES) RealTest.broken(f,"black"); }
}
