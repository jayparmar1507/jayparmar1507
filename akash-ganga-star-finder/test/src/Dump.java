package com.akashganga.sky;
public class Dump{ public static void main(String[] a)throws Exception{ for(java.lang.reflect.Field f:Shaders.class.getDeclaredFields()) if(f.getName().matches(".*_[VF]")) java.nio.file.Files.write(java.nio.file.Paths.get(a[0],f.getName()+(f.getName().endsWith("V")?".vert":".frag")),((String)f.get(null)).getBytes()); } }
