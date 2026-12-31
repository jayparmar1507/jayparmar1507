package com.para.silver;
import java.util.*;import java.awt.image.BufferedImage;
/** Look out.png SIZE COLUMNS t1,t2,...  [tilt=from:to:right:top ...] : pictures at those seconds after waking, all from one run of the real code. */
public class Look{ public static void main(String[] a)throws Exception{ Rig r=new Rig(Integer.parseInt(a[1])); String[] at=a[3].split(","); List<double[]> tilt=new ArrayList<>(); for(int i=4;i<a.length;i++){ String[] q=a[i].substring(5).split(":"); double[] d=new double[4]; for(int j=0;j<4;j++) d[j]=Double.parseDouble(q[j]); tilt.add(d); }
 List<BufferedImage> l=new ArrayList<>(); r.scene.patient=true; r.scene.wake(); int k=0; double t=0; long t0=System.nanoTime(); int n=0; for(;k<at.length;t+=1/30.){ double x=0,y=0; for(double[] d:tilt){ double w=Liquid.ease(d[0],d[0]+.25,t)*(1-Liquid.ease(d[1],d[1]+.3,t)); x+=d[2]*w; y+=d[3]*w; } r.right=x; r.top=y; r.step(1/30.); n++; if(t+1/60.>=Double.parseDouble(at[k])){ l.add(r.shot()); k++; } }
 Rig.sheet(l,Integer.parseInt(a[2]),a[0]); System.out.printf("%d pictures, %.0f ms each here; asleep %b apart %b%n",n,(System.nanoTime()-t0)/1e6/n,r.scene.liquid.asleep(),r.scene.liquid.apart); } }
