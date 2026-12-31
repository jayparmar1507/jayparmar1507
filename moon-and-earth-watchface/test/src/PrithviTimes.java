package com.chandra.prithvi;
import java.util.*;import java.awt.image.BufferedImage;
/** PrithviTimes out.png COLUMNS hh:mm,hh:mm,... [close|dim]: the hands at given local times. */
public class PrithviTimes{ public static void main(String[] a)throws Exception{ Rig r=new Rig(450,"Prithvi"); long day=Math.floorDiv(r.utc+r.zone,Hands.DAY)*Hands.DAY-r.zone; List<BufferedImage> l=new ArrayList<>(); for(String t:a[2].split(",")){ String[] q=t.split(":"); long u=day+(Integer.parseInt(q[0])*60L+Integer.parseInt(q[1]))*60000+50000; if(a.length>3&&a[3].equals("dim")) r.scene.still(u,u+r.zone,true); else if(a.length>3){ r.utc=u; r.scene.wake(); r.run(2.5,30); r.scene.touch(225,225); r.run(3,30); } else r.scene.still(u,u+r.zone,false); l.add(r.shot()); } Rig.sheet(l,Integer.parseInt(a[1]),a[0]); } }
