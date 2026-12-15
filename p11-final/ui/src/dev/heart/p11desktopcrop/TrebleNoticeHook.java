package dev.heart.p11desktopcrop;
import android.service.notification.StatusBarNotification;
import android.app.Notification;
import de.robv.android.xposed.*;
final class TrebleNoticeHook {
 private static boolean installed,logged;
 static synchronized void install(ClassLoader cl){
  if(installed)return;
  try{
   Class<?> filter=Class.forName("com.android.systemui.statusbar.notification.collection.coordinator.HideLocallyDismissedNotifsCoordinator$1",false,cl);
   Class<?> entry=Class.forName("com.android.systemui.statusbar.notification.collection.NotificationEntry",false,cl);
   entry.getDeclaredField("mSbn");
   filter.getDeclaredMethod("shouldFilterOut",entry,long.class);
   XposedHelpers.findAndHookMethod(filter,"shouldFilterOut",entry,long.class,new XC_MethodHook(){
    protected void afterHookedMethod(MethodHookParam p){
     if(p.hasThrowable())return;
     try{
      StatusBarNotification s=(StatusBarNotification)XposedHelpers.getObjectField(p.args[0],"mSbn");
      if(s!=null && "me.phh.treble.app".equals(s.getPackageName()) && s.getId()==1 &&
         "phh_treble_entry".equals(s.getNotification().getChannelId()) &&
         (s.getNotification().flags&Notification.FLAG_FOREGROUND_SERVICE)!=0){
       p.setResult(true);
       if(!logged){logged=true;XposedBridge.log("P11TrebleNotice: filtered exact persistent entry");}
      }
     }catch(Throwable t){XposedBridge.log("P11TrebleNotice: skip "+t);}
    }});
   installed=true;XposedBridge.log("P11TrebleNotice: installed");
  }catch(Throwable t){XposedBridge.log("P11TrebleNotice: not installed "+t);}
 }
}
