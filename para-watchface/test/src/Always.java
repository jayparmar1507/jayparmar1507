package com.para.silver;
import java.util.*;import java.awt.image.BufferedImage;import java.time.*;
/** Always out.png : the always-on picture and the picture for the list of faces at several times, and how much of the screen the always-on picture lights. */
public class Always{ static long at(int mo,int d,int h,int m,int s){ return LocalDateTime.of(2027,mo,d,h,m,s).toEpochSecond(ZoneOffset.UTC)*1000; }
 static String lit(BufferedImage i){ double s=0; int n=0,w=i.getWidth(); for(int y=0;y<w;y++)for(int x=0;x<w;x++){ int c=i.getRGB(x,y),q=Math.max(c>>16&255,Math.max(c>>8&255,c&255)); s+=q/255.; if(q>8) n++; } return String.format("%.2f%% of the points lit, %.2f%% of full light",100.*n/w/w,100*s/w/w); }
 public static void main(String[] a)throws Exception{ Rig r=new Rig(450); r.scene.patient=true; List<BufferedImage> l=new ArrayList<>(); long[] t={at(1,8,10,8,36),at(2,28,6,30,0),at(3,17,12,0,0),at(4,24,15,45,51)}; for(long q:t){ r.scene.ambient(q); l.add(r.shot()); System.out.println(lit(l.get(l.size()-1))); } for(long q:t){ r.scene.still(q,false); l.add(r.shot()); } Rig.sheet(l,4,a[0]); } }
