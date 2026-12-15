package dev.heart.p11desktopcrop;

import android.content.Context;
import android.content.pm.PackageManager;
import android.widget.ImageView;
import android.view.View;
import de.robv.android.xposed.XC_MethodHook;
import de.robv.android.xposed.XposedHelpers;
import de.robv.android.xposed.XposedBridge;

/** Hide only the visual layers of the keyguard device-entry icon on this WiFi P11. */
final class LockGlyphHook {
    private static final String TAG = "P11LockGlyph: ";
    private static boolean installed;
    private static int logged;
    static synchronized void install(ClassLoader loader) {
        if (installed) return;
        try {
            Class<?> target = Class.forName(
                    "com.android.systemui.keyguard.ui.view.DeviceEntryIconView", false, loader);
            Class<?> logger = Class.forName("com.android.systemui.log.TouchHandlingViewLogger", false, loader);
            target.getDeclaredConstructor(Context.class, logger);
            target.getDeclaredField("iconView");
            target.getDeclaredField("bgView");
            XposedHelpers.findAndHookConstructor(target, Context.class, logger, new XC_MethodHook() {
                @Override protected void afterHookedMethod(MethodHookParam h) {
                    if (h.hasThrowable()) return;
                    try {
                        View parent = (View) h.thisObject;
                        if (parent.getContext().getPackageManager().hasSystemFeature(
                                PackageManager.FEATURE_FINGERPRINT)) return;
                        ImageView foreground = (ImageView) XposedHelpers.getObjectField(parent, "iconView");
                        ImageView background = (ImageView) XposedHelpers.getObjectField(parent, "bgView");
                        if (!matches(parent, foreground, "device_entry_icon_fg")
                                || !matches(parent, background, "device_entry_icon_bg")) return;
                        // Independent visual multiplier: normal alpha, layout, drawable state,
                        // accessibility and touch handling remain controlled by SystemUI.
                        foreground.setTransitionAlpha(0f);
                        background.setTransitionAlpha(0f);
                        if (++logged <= 6) XposedBridge.log(TAG + "hidden fg="
                                + foreground.getTransitionAlpha() + " bg=" + background.getTransitionAlpha());
                    } catch (Throwable e) {
                        XposedBridge.log(TAG + "skip: " + e);
                    }
                }
            });
            installed = true;
            XposedBridge.log(TAG + "constructor hook installed");
        } catch (Throwable e) {
            XposedBridge.log(TAG + "not installed: " + e);
        }
    }
    private static boolean matches(View parent, ImageView child, String name) {
        return child != null && child.getParent() == parent
                && "com.android.systemui".equals(child.getResources().getResourcePackageName(child.getId()))
                && name.equals(child.getResources().getResourceEntryName(child.getId()));
    }
}
