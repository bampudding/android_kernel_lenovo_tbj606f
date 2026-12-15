package de.robv.android.xposed;
public class XposedBridge {
    public static void log(String text) {}
    public static void log(Throwable t) {}
    public static Object hookAllConstructors(Class<?> clazz, XC_MethodHook callback) { return null; }
}
