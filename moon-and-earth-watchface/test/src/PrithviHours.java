package com.chandra.prithvi;
import java.util.*;import java.awt.image.BufferedImage;
/** PrithviHours out.png ZONE 2027-01-10 [close]: every third hour of a local day in one time zone; with "close" the closer look. */
public class PrithviHours{ public static void main(String[] a)throws Exception{ Rig r=new Rig(450,"Prithvi"); double z=Double.parseDouble(a[1]); r.zone=(long)(z*3600000); long day=java.time.Instant.parse(a[2]+"T00:00:00Z").toEpochMilli()-r.zone; List<BufferedImage> l=new ArrayList<>();
 for(int h=0;h<8;h++){ r.utc=day+h*10800000L+(h*7+3)*60000L; r.scene.wake(); r.run(2.4,30); if(a.length>3){ r.scene.touch(225,225); r.run(6,30); } l.add(r.shot()); } Rig.sheet(l,4,a[0]); } }
