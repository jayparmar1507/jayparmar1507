package com.akashganga.sky;
/** Writes every shader into a folder, for glslangValidator. */
public class Dump{ public static void main(String[] a)throws Exception{ for(Class<?> c:new Class<?>[]{Shaders.class,Jewels.class}) for(java.lang.reflect.Field f:c.getDeclaredFields()) if(f.getName().matches(".*_[VF]")){ f.setAccessible(true); java.nio.file.Files.write(java.nio.file.Paths.get(a[0],f.getName()+(f.getName().endsWith("V")?".vert":".frag")),((String)f.get(null)).getBytes()); } } }
