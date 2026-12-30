package com.akashganga.sky;
import java.util.*;
/** opening, sweep to a target, step forward, leave: one picture every "gap" seconds */
public class Strip{ public static void main(String[] a)throws Exception{ Rig r=new Rig(300); r.utc=java.time.Instant.parse(a[1]).toEpochMilli(); r.sky.update(Astro.days(r.utc),r.lat,r.lon); Thing h=r.find(a[2].replace('_',' ')); double gap=Double.parseDouble(a[3]); int n=Integer.parseInt(a[4]); double al=h.altitude(),az=Math.atan2(h.now[0],h.now[1])/Astro.RAD; List<java.awt.image.BufferedImage> l=new ArrayList<>(); double t=0; int sub=(int)Math.round(gap*20);
 for(int i=0;i<n;i++){ for(int k=0;k<sub;k++){ t+=1/20.; double w=Astro.smooth(2.0,3.4,t)*(1-Astro.smooth(7.6,8.6,t)); r.view=Rig.aim(al*w+(al+22)*(1-w),az+(1-w)*-38+Math.sin(t*3)*.4,6*(1-w)); r.run(1/20.,20); } l.add(r.shot()); } Rig.sheet(l,8,a[0]); } }
