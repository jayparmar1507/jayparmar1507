package com.akashganga.sky;
import android.opengl.EGL14;import org.junit.*;import org.junit.runner.RunWith;import org.robolectric.*;import org.robolectric.annotation.Config;
@RunWith(RealTest.Runner.class) @Config(sdk=33) public class StepTest{
 @Test public void diary(){ Spare.Diary d=new Spare.Diary(RuntimeEnvironment.getApplication()); System.out.println("GLASS diary "+d.begin()+" "+d.begin()); d.at("here"); System.out.println("GLASS third "+d.begin()+", then "+d.begin()); }
 @Test public void probe(){ EGL14.RULE=RealTest.RULE; System.out.println("GLASS trouble "+Spare.trouble()+" "+EGL14.log); } }
