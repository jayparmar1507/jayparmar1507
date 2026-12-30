package com.akashganga.sky;
import java.util.*;
public class Look{ public static void main(String[] a)throws Exception{ Rig r=new Rig(450); r.utc=java.time.Instant.parse(a[1]).toEpochMilli(); r.sky.update(Astro.days(r.utc),r.lat,r.lon); List<java.awt.image.BufferedImage> l=new ArrayList<>(); r.finder.opening=1;
 for(int i=2;i<a.length;i++){ String[] q=a[i].split(":"); double t=q.length>1?Double.parseDouble(q[1]):4; r.finder.focus=null; r.finder.near=null; r.finder.settled=0; r.finder.leaving=false; if(q[0].startsWith("@")){ String[] z=q[0].substring(1).split(","); r.view=Rig.aim(Double.parseDouble(z[0]),Double.parseDouble(z[1]),0); } else { Thing h=r.find(q[0].replace('_',' ')); r.view=Rig.at(h.now,1.2,1.5); }
  long s=System.nanoTime(); r.run(t,12); l.add(r.shot()); System.out.println(q[0]+" focus "+(r.finder.focus==null?"-":r.finder.focus.name)+" forward "+String.format("%.2f",r.finder.forward)+" ms/frame "+(System.nanoTime()-s)/1e6/Math.round(t*12)); }
 Rig.sheet(l,Math.min(4,l.size()),a[0]); } }
