#!/system/bin/sh
p11_device() {
 [ "$(getprop ro.product.vendor.device)" = J606F ] &&
 [ "$(getprop ro.boot.slot_suffix)" = _a ] &&
 [ "$(getprop ro.build.version.sdk)" = 37 ] &&
 [ "$(getprop ro.build.id)" = CP2A.260605.016 ]
}
hash_equal() {
 [ -f "$1" ] && [ "$(sha256sum "$1" | cut -d ' ' -f1)" = "$2" ]
}
p11_services() { hash_equal "/system/framework/services.jar" 5462ba4445e647c3ce157491adb76a92a2ab5daf53b561600d1eae92123b47e4; }
p11_animation() { hash_equal "/system/lib64/libbootanimation_preapex.so" 2134ab55774aa148f9d9ca80e36277c08ee908198434f1a3c547c0df98518131; }
p11_pcs() { hash_equal "/system/product/priv-app/DeviceIntelligenceNetworkPrebuiltAstrea/DeviceIntelligenceNetworkPrebuiltAstrea.apk" 71cb6f93cb84da4c90e75e8775da4df46aa166e9c1efb4ab7cb9d7197eedccdd; }
p11_wifi() { hash_equal "/system/apex/com.android.wifi.apex" a1b4cf89963a8685609af47dacc605923bc9211a5e6228601e8b1a610aa0a281; }
p11_bt() { hash_equal "/system/apex/com.android.bt.apex" 9c49278d63e8e1a9106a2b759d56ce94d691b4c0fbf1f0c97661879644dbb935; }
p11_identity() {
 p11_device &&
 [ "$(getprop ro.product.vendor.brand)" = Lenovo ] &&
 [ "$(getprop ro.product.vendor.manufacturer)" = LENOVO ] &&
 [ "$(getprop ro.product.vendor.model)" = "Lenovo TB-J606F" ] &&
 [ "$(getprop ro.product.vendor.name)" = m11_prc_wifi ]
}
p11_wifi_active() {
 p11_wifi &&
 hash_equal /apex/com.android.wifi/javalib/service-wifi.jar 1a0a946b82c00340b548fd2749c7836429b05ce013da3e494e8aba286fc5865e &&
 hash_equal /apex/com.android.wifi/javalib/framework-wifi.jar 4b8505741229ac2a86ba75554c0abc4071ee26db2bbbfedc5c2c2f06fddc9fba
}
p11_blur() {
 hash_equal /system/bin/surfaceflinger 89f18940b6b983f3b3ab3f70062099384fb706319d88b3105720aef7cfe6b018 &&
 hash_equal /system/etc/aconfig_flags.pb 1cbe518f8d20717022acf43fd30228d73516af4e3674d643e063a0166e579aa9
}
p11_art() {
 hash_equal /apex/com.android.art/bin/artd 9517067b34a7b814b56e31e59350d2f9103560320d21bfdb31e89b323529552c &&
 hash_equal /apex/com.android.art/javalib/service-art.jar ea24cbcd49188416bda64d1a1c24e12483e73fc8118cd61fe3b475cc0d1445d6
}
p11_render() {
 hash_equal /system/bin/surfaceflinger 89f18940b6b983f3b3ab3f70062099384fb706319d88b3105720aef7cfe6b018 &&
 hash_equal /system/lib64/libhwui.so f277fabb0231d407a78f9dd162af829361fee196df2f827d00d0d8340a57901d &&
 hash_equal /vendor/build.prop 628ec774dd4a40d65b1321d572824f75da13457d384fffd24c670bd4c8034dbe
}

# Exact R13/#1519 combination; leave the older opt-in renderer gate untouched.
p11_gpu_r13() {
 p11_identity && p11_services &&
 { [ "$(uname -v)" = '#1519 SMP PREEMPT Mon Dec 14 00:00:00 UTC 2026' ] || [ "$(uname -v)" = '#1520 SMP PREEMPT Mon Dec 14 00:00:00 UTC 2026' ] || [ "$(uname -v)" = '#1521 SMP PREEMPT Mon Dec 14 00:00:00 UTC 2026' ] || [ "$(uname -v)" = '#1522 SMP PREEMPT Mon Dec 14 00:00:00 UTC 2026' ]; } &&
 hash_equal /vendor/build.prop acb06f5171756666ba9224989c068b5a3be33bd64bc00abbc00c3afb9ac93d5f &&
 hash_equal /system/lib64/libhwui.so f277fabb0231d407a78f9dd162af829361fee196df2f827d00d0d8340a57901d &&
 hash_equal /system/bin/surfaceflinger 89f18940b6b983f3b3ab3f70062099384fb706319d88b3105720aef7cfe6b018
}
