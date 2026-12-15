#!/system/bin/sh
# Optional user-approved Wi-Fi-only P11 cleanup. Reversible; no data deletion.
set -e
[ "$(getprop ro.product.model)" = "Lenovo TB-J606F" ] || exit 1
[ "$(getprop ro.build.version.sdk)" = "37" ] || exit 1
case "${1:-}" in disable) op=disable-user;; restore) op=default-state;; *) echo 'usage: cleanup-user0.sh disable|restore'; exit 2;; esac
for p in com.android.gallery3d com.android.contacts org.lineageos.aperture com.android.dialer com.android.messaging com.android.music com.google.android.apps.googlecamera.fishfood com.google.android.projection.gearhead com.android.cellbroadcastreceiver com.android.cellbroadcastreceiver.module com.google.android.apps.wellbeing com.google.android.accessibility.switchaccess com.google.android.apps.safetyhub com.android.emergency com.google.android.accessibility.soundamplifier com.google.audio.hearing.visualization.accessibility.scribe com.android.stk; do
  pm path "$p" >/dev/null 2>&1 || continue
  pm "$op" --user 0 "$p"
done
