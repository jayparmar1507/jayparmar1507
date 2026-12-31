# Names and code stay as they are; only what is never used is left out. So what is tried in the tests is what runs on the watch.
-dontobfuscate
-dontoptimize
-keepattributes *Annotation*,Signature,InnerClasses,EnclosingMethod,SourceFile,LineNumberTable
-keepclasseswithmembernames,includedescriptorclasses class * { native <methods>; }
-keepclassmembers enum * { public static **[] values(); public static ** valueOf(java.lang.String); }
-keepclassmembers class * implements android.os.Parcelable { public static final ** CREATOR; }
-keep @androidx.annotation.Keep class * { *; }
-keepclassmembers class * { @androidx.annotation.Keep *; }
-keep class com.chandra.prithvi.** { *; }
# notes for the compiler only
-dontwarn org.jetbrains.annotations.**
# the library's page for setting up complications; this face has none, so it is never opened
-dontwarn androidx.activity.ComponentActivity
