package com.thunder.hammer;
import java.util.*;import java.awt.image.BufferedImage;
/** Lean out.png size: the resting face tilted to each side, and in the light of the far lightning. */
public class Lean{ public static void main(String[] a)throws Exception{ Rig r=new Rig(Integer.parseInt(a[1])); List<BufferedImage> l=new ArrayList<>(); r.scene.wake(); r.run(2,30); for(double[] t:new double[][]{{-22,0},{22,0},{0,22}}){ r.right=t[0]; r.top=t[1]; r.step(.033); l.add(r.shot()); } r.right=r.top=0; double top=0; BufferedImage b=null; for(int i=0;i<900;i++){ r.step(1/30.); if(i%3==0){ BufferedImage p=r.shot(); double v=Wear.light(p)[1]; if(v>top){ top=v; b=p; } } } l.add(b); Rig.sheet(l,2,a[0]); } }
