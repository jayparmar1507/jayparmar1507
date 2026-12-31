package com.chandra.prithvi;
/** ChandraDump FIRST STEP COUNT: the direction to the Sun as the face works it out, for a comparison with other programs. Milliseconds since 1970. */
public class ChandraDump{ public static void main(String[] a){ long t=Long.parseLong(a[0]),s=Long.parseLong(a[1]); for(int i=0;i<Integer.parseInt(a[2]);i++,t+=s){ double[] v=ChandraSky.sun(t); System.out.printf("%d %.6f %.6f %.6f%n",t,v[0],v[1],v[2]); } } }
