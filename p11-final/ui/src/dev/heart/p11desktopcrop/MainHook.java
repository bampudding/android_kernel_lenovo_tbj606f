package dev.heart.p11desktopcrop;
import android.graphics.Rect;
import android.os.Build;
import android.os.IBinder;
import android.view.SurfaceControl;
import de.robv.android.xposed.IXposedHookLoadPackage;
import de.robv.android.xposed.XC_MethodHook;
import de.robv.android.xposed.XposedBridge;
import de.robv.android.xposed.XposedHelpers;
import de.robv.android.xposed.callbacks.XC_LoadPackage;
import java.lang.reflect.Method;
import java.util.List;

public final class MainHook implements IXposedHookLoadPackage {
    private static final String TAG = "P11DesktopCrop: ";
    private static final String SYSTEMUI = "com.android.systemui";
    private static int errors;
    private static int numPatched;
    private static Object call(Object object, String name) {
        return XposedHelpers.callMethod(object, name);
    }
    private static int number(Object object, String name) {
        return ((Number) call(object, name)).intValue();
    }
    @Override public void handleLoadPackage(XC_LoadPackage.LoadPackageParam p) {
        if (!SYSTEMUI.equals(p.packageName) || !SYSTEMUI.equals(p.processName)) return;
        if (Build.VERSION.SDK_INT != 37 || !"Lenovo TB-J606F".equals(Build.MODEL)) return;
        LockGlyphHook.install(p.classLoader);
        StatusBarBalanceHook.install(p.classLoader);
        TrebleNoticeHook.install(p.classLoader);
        try {
            ClassLoader cl = p.classLoader;
            Class<?> handler = Class.forName("com.android.wm.shell.transition.DefaultTransitionHandler", false, cl);
            Class<?> infoClass = Class.forName("android.window.TransitionInfo", false, cl);
            Class<?> changeClass = Class.forName("android.window.TransitionInfo$Change", false, cl);
            Class<?> callbackClass = Class.forName("com.android.wm.shell.transition.Transitions$TransitionFinishCallback", false, cl);
            Method method = handler.getDeclaredMethod("startAnimation", IBinder.class,
                    infoClass, SurfaceControl.Transaction.class, SurfaceControl.Transaction.class, callbackClass);
            if (method.getReturnType() != boolean.class) return;
            Method independent = infoClass.getMethod("isIndependent", changeClass, infoClass);
            XposedHelpers.findAndHookMethod(handler, "startAnimation", IBinder.class,
                    infoClass, SurfaceControl.Transaction.class, SurfaceControl.Transaction.class,
                    callbackClass, new XC_MethodHook() {
                        @Override protected void beforeHookedMethod(MethodHookParam h) {
                            try {
                                Object info = h.args[1];
                                if (info == null || number(info,"getType") != 1
                                        || number(info,"getFlags") != 0 || number(info,"getRootCount") != 1) return;
                                List<?> changes = (List<?>) call(info,"getChanges");
                                if (changes == null || changes.isEmpty()) return;
                                for (Object change : changes) {
                                Object task = call(change,"getTaskInfo");
                                if (task == null || number(change,"getMode") != 1) continue;
                                Rect start = (Rect) call(change,"getStartAbsBounds");
                                Rect end = (Rect) call(change,"getEndAbsBounds");
                                if (start == null || end == null) continue;
                                if (!CropPolicy.eligible(number(info,"getType"), number(info,"getFlags"),
                                        number(info,"getRootCount"), changes.size(), number(change,"getMode"),
                                        (Boolean) independent.invoke(null,change,info),
                                        (Boolean) call(task,"isFreeform"),
                                        XposedHelpers.getIntField(task,"topActivityType"),
                                        XposedHelpers.getIntField(task,"userId"),
                                        number(change,"getStartDisplayId"), number(change,"getEndDisplayId"),
                                        number(change,"getStartRotation"), number(change,"getEndRotation"),
                                        start.equals(end), end.width(), end.height())) continue;
                                SurfaceControl leash = (SurfaceControl) call(change,"getLeash");
                                if (leash == null || !leash.isValid()) continue;
                                SurfaceControl.Transaction tx = (SurfaceControl.Transaction) h.args[2];
                                if (tx == null) return;
                                // Append crop to the existing start transaction. Never apply it here.
                                tx.setCrop(leash, new Rect(0,0,end.width(),end.height()));
                                if (++numPatched <= 30) XposedBridge.log(TAG + "crop task="
                                        + XposedHelpers.getIntField(task,"taskId") + " "
                                        + end.width() + "x" + end.height() + " changes=" + changes.size());
                                }
                            } catch (Throwable e) {
                                if (++errors <= 3) XposedBridge.log(TAG + "skip: " + e);
                            }
                        }
                    });
            XposedBridge.log(TAG + "hook installed in SystemUI");
        } catch (Throwable e) {
            XposedBridge.log(TAG + "not installed: " + e);
        }
    }
}
