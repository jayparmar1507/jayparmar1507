package com.thunder.hammer;
import java.util.*;import java.awt.image.BufferedImage;
/** Look out.png size columns times: the face so many seconds after waking; t and a number: so many seconds after a touch; a: always-on; s: the picture for the list. */
public class Look{ public static void main(String[] a)throws Exception{ Rig r=new Rig(Integer.parseInt(a[1])); List<BufferedImage> l=new ArrayList<>(); boolean touched=false; double at=0; r.scene.wake(); if(!r.scene.ready(5)) throw new Exception("film: "+r.scene.trouble());
 for(String s:a[3].split(",")){ if(s.equals("a")){ r.scene.ambient(r.utc,r.utc+r.zone); l.add(r.shot()); continue; } if(s.equals("s")){ r.scene.still(r.utc,r.utc+r.zone,false); l.add(r.shot()); continue; } boolean t=s.startsWith("t"); double v=Double.parseDouble(t?s.substring(1):s); if(t&&!touched){ touched=true; r.scene.touch(200,200); at=0; }
  while(at<v-1e-9){ double d=Math.min(1/30.,v-at); if(touched) film(r); r.step(d); at+=d; } l.add(r.shot()); } Rig.sheet(l,Integer.parseInt(a[2]),a[0]); }
 /** the software chip is slow, so the film's thread gets the time it would have on a watch */
 static void film(Rig r)throws Exception{ Thread.sleep(25); } }
