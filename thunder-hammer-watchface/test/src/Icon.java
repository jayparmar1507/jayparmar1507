package com.thunder.hammer;
import java.awt.*;import java.awt.geom.*;import java.awt.image.BufferedImage;import java.time.Instant;
/** Icon RES : the picture for the list of faces, from the real face, round on nothing. */
public class Icon{
 static BufferedImage round(BufferedImage s,int w,double grow){ BufferedImage o=new BufferedImage(w,w,2); Graphics2D g=o.createGraphics(); g.setRenderingHint(RenderingHints.KEY_ANTIALIASING,RenderingHints.VALUE_ANTIALIAS_ON); g.setPaint(Color.BLACK); g.fill(new Ellipse2D.Double(0,0,w,w)); g.setComposite(AlphaComposite.SrcAtop); int d=(int)Math.round(w*grow); BufferedImage t=new BufferedImage(d,d,1); t.getGraphics().drawImage(s.getScaledInstance(d,d,Image.SCALE_AREA_AVERAGING),0,0,null); g.drawImage(t,(w-d)/2,(w-d)/2,null); return o; }
 public static void main(String[] a)throws Exception{ Rig r=new Rig(900); long t=Instant.parse("2027-01-01T04:39:36Z").toEpochMilli(); r.scene.still(t,t+19800000,false); BufferedImage s=r.shot(); Rig.save(round(s,450,1),a[0]+"/drawable-nodpi/preview.png"); } }
