#!/system/bin/sh
set -eu
MODDIR=${0%/*}
. "$MODDIR/guard.sh"
p11_device && p11_pcs || exit 1
pkg=com.google.android.as.oss
expected=/system/product/priv-app/DeviceIntelligenceNetworkPrebuiltAstrea/DeviceIntelligenceNetworkPrebuiltAstrea.apk
[ "$(pm path "$pkg")" = "package:$expected" ] || { echo "PCS active APK changed; held"; exit 1; }
case "${1:-status}" in
 apply)
  if pm list packages -d --user 0 | grep -qx "package:$pkg"; then exit 0; fi
  state=$(dumpsys package "$pkg" | sed -n '/User 0:/s/.* enabled=\([0-9]*\) .*/\1/p' | head -1)
  case "$state" in 0|1) ;; *) echo "Unknown PCS user state"; exit 1;; esac
  [ -f "$MODDIR/pcs-state.before" ] || printf '%s\n' "$state" > "$MODDIR/pcs-state.before"
  pm disable-user --user 0 "$pkg"
  pm list packages -d --user 0 | grep -x "package:$pkg"
 ;;
 rollback)
  [ -f "$MODDIR/pcs-state.before" ] || exit 0
  if pm list packages -d --user 0 | grep -qx "package:$pkg"; then
   case "$(cat "$MODDIR/pcs-state.before")" in
    0) pm default-state --user 0 "$pkg";;
    1) pm enable --user 0 "$pkg";;
    *) exit 1;;
   esac
  fi
  rm -f "$MODDIR/pcs-state.before"
 ;;
 status) pm list packages -d --user 0 | grep -x "package:$pkg" || true;;
 *) exit 2;;
esac
