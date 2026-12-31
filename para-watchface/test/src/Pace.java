package com.para.silver;
import java.io.*;import java.nio.*;import java.nio.file.*;import java.lang.management.*;
/** What the liquid alone costs, in processor time, so that other work on the computer does not matter. */
public class Pace{ public static void main(String[] a)throws Exception{ Liquid l=new Liquid(ByteBuffer.wrap(Files.readAllBytes(Paths.get(System.getenv("APP"),"assets","drops.bin")))); ThreadMXBean b=ManagementFactory.getThreadMXBean(); for(int turn=0;turn<5;turn++){ l.wake(); for(int i=0;i<330;i++) l.advance(0,0); long t=b.getCurrentThreadCpuTime(); for(int i=0;i<1500;i++){ l.stir(); l.advance(12*Math.sin(i/40.),9); } System.out.printf("liquid: %.3f ms a step%n",(b.getCurrentThreadCpuTime()-t)/1e6/1500); } } }
