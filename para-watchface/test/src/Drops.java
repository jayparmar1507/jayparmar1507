package com.para.silver;
import java.io.*;import java.nio.*;
/** Makes assets/drops.bin: how the drops lie before the watch wakes. */
public class Drops{ public static void main(String[] a)throws Exception{ ByteBuffer b=Liquid.scatter(); byte[] q=new byte[b.remaining()]; b.get(q); try(FileOutputStream o=new FileOutputStream(a[0])){ o.write(q); } System.out.println(ByteBuffer.wrap(q).getInt()+" particles, "+q.length+" bytes"); } }
