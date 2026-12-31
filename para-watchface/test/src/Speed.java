package com.para.silver;
/** How long the parts take on this computer. */
public class Speed{ public static void main(String[] a)throws Exception{ Rig r=new Rig(450); Liquid l=r.scene.liquid; for(int turn=0;turn<4;turn++){ l.wake(); for(int i=0;i<300;i++) l.advance(0,0); long t=System.nanoTime(); int n=0; for(int i=0;i<600;i++){ l.stir(); l.advance(12*Math.sin(i/40.),9); n++; } System.out.printf("liquid: %.3f ms a step%n",(System.nanoTime()-t)/1e6/n); }
 java.nio.ByteBuffer b=java.nio.ByteBuffer.allocateDirect(l.n*16); long t=System.nanoTime(); for(int i=0;i<200;i++){ b.clear(); l.surface(b); } System.out.printf("skin points: %.3f ms%n",(System.nanoTime()-t)/2e8);
 r.scene.patient=true; r.scene.wake(); r.run(4,30); r.shot(); for(int k=0;k<2;k++){ t=System.nanoTime(); for(int i=0;i<40;i++){ if(k==0) r.scene.liquid.stir(); r.step(1/30.); } r.shot(); System.out.printf("%s: %.1f ms a picture%n",k==0?"moving":"at rest",(System.nanoTime()-t)/4e7); if(k==0) r.run(3,30); } } }
