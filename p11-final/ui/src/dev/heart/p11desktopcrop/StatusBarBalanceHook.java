package dev.heart.p11desktopcrop;
import android.content.Context;
import android.content.res.Configuration;
import android.graphics.Insets;
import android.view.*;
import de.robv.android.xposed.*;
final class StatusBarBalanceHook {
 static final String TAG="P11StatusBar: ";
 static boolean installed;
 static int logs,errors;
 static int dp(Context c,int n){return Math.round(n*c.getResources().getDisplayMetrics().density);}
 static boolean eligible(Context c){
  if(c==null||c.getResources().getConfiguration().smallestScreenWidthDp<600)return false;
  Display d=c.getDisplay();
  if(d==null||d.getDisplayId()!=0)return false;
  DisplayCutout cut=d.getCutout();
  return cut==null||(cut.getBoundingRects().isEmpty()&&cut.getSafeInsetTop()==0&&cut.getSafeInsetBottom()==0&&cut.getSafeInsetLeft()==0&&cut.getSafeInsetRight()==0&&Insets.NONE.equals(cut.getWaterfallInsets()));
 }
 static void err(Throwable t){if(++errors<=5)XposedBridge.log(TAG+"skip: "+t);}
 static void log(String s){if(++logs<=20)XposedBridge.log(TAG+s);}
 static View child(View v,String name){
  int id=v.getResources().getIdentifier(name,"id","com.android.systemui");
  return id==0?null:v.findViewById(id);
 }
 static void height(View v,int h){
  if(v==null)return;
  ViewGroup.LayoutParams p=v.getLayoutParams();
  if(p!=null&&p.height!=h){p.height=h;v.setLayoutParams(p);}
 }
 static void pad(View v){
  if(v!=null&&(v.getPaddingTop()!=0||v.getPaddingBottom()!=0))
   v.setPaddingRelative(v.getPaddingStart(),0,v.getPaddingEnd(),0);
 }
 static void balance(View v,boolean kg){
  if(!eligible(v.getContext()))return;
  int total=dp(v.getContext(),36),row=dp(v.getContext(),26);
  height(v,total);
  View icons=child(v,"system_icons");pad(icons);
  if(!kg){height(icons,row);pad(child(v,"status_bar_contents"));}
  else{pad(child(v,"status_icon_area"));pad(child(v,"keyguard_carrier_text"));}
  log("view "+(kg?"keyguard":"normal")+" height="+total+" row="+row);
 }
 static void params(WindowManager.LayoutParams p,int total,boolean rotate){
  if(p==null||p.type!=2000)return;
  if(p.height>0)p.height=Math.max(p.height,total);
  Object[] ps=(Object[])XposedHelpers.getObjectField(p,"providedInsets");
  if(ps!=null)for(Object item:ps){
   int type=((Number)XposedHelpers.callMethod(item,"getType")).intValue();
   if(type==WindowInsets.Type.statusBars()||type==WindowInsets.Type.tappableElement())
    XposedHelpers.callMethod(item,"setInsetsSize",Insets.of(0,total,0,0));
  }
  if(rotate){
   Object[] rr=(Object[])XposedHelpers.getObjectField(p,"paramsForRotation");
   if(rr!=null)for(Object o:rr)if(o instanceof WindowManager.LayoutParams&&o!=p)params((WindowManager.LayoutParams)o,total,false);
  }
 }
 static synchronized void install(ClassLoader cl){
  if(installed)return;
  try{
   Class<?> phone=Class.forName("com.android.systemui.statusbar.phone.PhoneStatusBarView",false,cl);
   Class<?> kg=Class.forName("com.android.systemui.statusbar.phone.KeyguardStatusBarView",false,cl);
   Class<?> controller=Class.forName("com.android.systemui.statusbar.window.StatusBarWindowControllerImpl",false,cl);
   Class<?> wv=Class.forName("com.android.systemui.statusbar.window.StatusBarWindowView",false,cl);
   Class<?> wm=Class.forName("android.view.WindowManagerImpl",false,cl);
   Class<?> provider=Class.forName("android.view.InsetsFrameProvider",false,cl);
   Class<?> ip=Class.forName("com.android.systemui.statusbar.layout.StatusBarContentInsetsProvider",false,cl);
   phone.getDeclaredMethod("updateStatusBarHeight");
   controller.getDeclaredMethod("getBarLayoutParamsForRotation",int.class);
   wm.getDeclaredMethod("addView",View.class,ViewGroup.LayoutParams.class);
   wm.getDeclaredMethod("updateViewLayout",View.class,ViewGroup.LayoutParams.class);
   provider.getDeclaredMethod("getType");
   provider.getDeclaredMethod("setInsetsSize",Insets.class);
   WindowManager.LayoutParams.class.getDeclaredField("providedInsets");
   WindowManager.LayoutParams.class.getDeclaredField("paramsForRotation");
   kg.getDeclaredMethod("onFinishInflate");
   kg.getDeclaredMethod("onConfigurationChanged",Configuration.class);
   kg.getDeclaredMethod("setDisplayCutout",DisplayCutout.class,ip);
   XC_MethodHook vh=new XC_MethodHook(){
    protected void afterHookedMethod(MethodHookParam h){
     if(!h.hasThrowable())try{balance((View)h.thisObject,kg.isInstance(h.thisObject));}catch(Throwable t){err(t);}
    }};
   XC_MethodHook wh=new XC_MethodHook(){
    protected void beforeHookedMethod(MethodHookParam h){
     try{
      if(!wv.isInstance(h.args[0])||!(h.args[1] instanceof WindowManager.LayoutParams))return;
      View v=(View)h.args[0];WindowManager.LayoutParams p=(WindowManager.LayoutParams)h.args[1];
      if(!eligible(v.getContext())||p.type!=2000)return;
      params(p,dp(v.getContext(),36),true);log("window height="+p.height+" inset="+dp(v.getContext(),36));
     }catch(Throwable t){err(t);}
    }};
   XposedHelpers.findAndHookMethod(wm,"addView",View.class,ViewGroup.LayoutParams.class,wh);
   XposedHelpers.findAndHookMethod(wm,"updateViewLayout",View.class,ViewGroup.LayoutParams.class,wh);
   XposedHelpers.findAndHookMethod(controller,"getBarLayoutParamsForRotation",int.class,new XC_MethodHook(){
    protected void afterHookedMethod(MethodHookParam h){
     if(!h.hasThrowable())try{
      Context c=(Context)XposedHelpers.getObjectField(h.thisObject,"mContext");
      if(eligible(c))params((WindowManager.LayoutParams)h.getResult(),dp(c,36),false);
     }catch(Throwable t){err(t);}
    }});
   XposedHelpers.findAndHookMethod(phone,"updateStatusBarHeight",vh);
   XposedHelpers.findAndHookMethod(kg,"onFinishInflate",vh);
   XposedHelpers.findAndHookMethod(kg,"onConfigurationChanged",Configuration.class,vh);
   XposedHelpers.findAndHookMethod(kg,"setDisplayCutout",DisplayCutout.class,ip,vh);
   installed=true;XposedBridge.log(TAG+"window/insets/view hooks installed");
   try{
    Class<?> utils=Class.forName("com.android.internal.policy.SystemBarUtils",false,cl);
    XC_MethodHook hh=new XC_MethodHook(){
     protected void afterHookedMethod(MethodHookParam h){
      if(!h.hasThrowable())try{Context c=(Context)h.args[0];if(eligible(c))h.setResult(Math.max((Integer)h.getResult(),dp(c,36)));}catch(Throwable t){err(t);}
     }};
    XposedHelpers.findAndHookMethod(utils,"getStatusBarHeight",Context.class,hh);
    XposedHelpers.findAndHookMethod(utils,"getStatusBarHeightForRotation",Context.class,int.class,hh);
   }catch(Throwable t){err(t);}
  }catch(Throwable t){XposedBridge.log(TAG+"not installed: "+t);}
 }
}
