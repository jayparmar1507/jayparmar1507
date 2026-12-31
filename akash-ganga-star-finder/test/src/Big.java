package com.akashganga.sky;
import java.util.*;
/** The dial at one moment, larger than life: Big out.png time pixels seconds leanX,leanY ... */
public class Big{ public static void main(String[] a)throws Exception{ int n=Integer.parseInt(a[2]); Rig r=new Rig(n); r.utc=java.time.Instant.parse(a[1]).toEpochMilli(); r.sky.update(Astro.days(r.utc),r.lat,r.lon); List<java.awt.image.BufferedImage> l=new ArrayList<>(); r.view=Rig.aim(5,0,0); r.scene.wake();
 for(int i=3;i<a.length;i++){ String[] q=a[i].split(","); r.run(Double.parseDouble(q[0]),10); l.add(r.shot()); } Rig.sheet(l,Math.min(3,l.size()),a[0]); } }
