#!/system/bin/sh
set -eu
MODDIR=${0%/*}
. "$MODDIR/guard.sh"
[ "$(id -u)" = 0 ] || { echo "Authorized root required"; exit 1; }
p11_device && p11_wifi_active && p11_services || { echo "ROM changed; revalidate"; exit 1; }
[ "$(getprop sys.boot_completed)" = 1 ] || exit 1
FLAGS="android.net.wifi.flags.deprecate_wificond com.android.wifi.flags.nl80211_proxy_enabled com.android.wifi.flags.wificond_to_nl80211_migration"
case "${1:-status}" in
 status)
  aflags list > "$MODDIR/wifi-current.txt"
  grep -E 'deprecate_wificond|nl80211_proxy_enabled|wificond_to_nl80211_migration' "$MODDIR/wifi-current.txt" || true
  cmd wifi list-scan-results | awk 'NR>1 {n++} END {print "scan results:",n+0}'
 ;;
 apply)
  [ ! -e "$MODDIR/wifi-before.txt" ] || { echo "Already staged; use status or rollback"; exit 1; }
  aflags list > "$MODDIR/wifi-preflight.txt"
  for f in $FLAGS; do
   pkg=${f%.*}; name=${f##*.}
   row=$(awk -v p="$pkg" -v n="$name" '$1==p && $2==n {print}' "$MODDIR/wifi-preflight.txt")
   [ -n "$row" ] && echo "$row" | grep -q 'read-write' || { echo "Flag unavailable or immutable: $f"; exit 1; }
   if echo "$row" | grep -Eq '(^|[[:space:]])local([[:space:]]|$)|\(->'; then echo "Existing override/staged flag: $f"; exit 1; fi
  done
  cp "$MODDIR/wifi-preflight.txt" "$MODDIR/wifi-before.txt"
  : > "$MODDIR/wifi-applied.txt"
  for f in $FLAGS; do
   echo "$f" >> "$MODDIR/wifi-applied.txt"
   if ! aflags disable "$f"; then
    echo "Staging failed; reverting attempted changes"
    while read -r doneflag; do aflags unset "$doneflag" || true; done < "$MODDIR/wifi-applied.txt"
    exit 1
   fi
  done
  aflags list > "$MODDIR/wifi-staged.txt"
  grep -E 'deprecate_wificond|nl80211_proxy_enabled|wificond_to_nl80211_migration' "$MODDIR/wifi-staged.txt" || true
  echo "Staged through Android aflags; inspect rows then reboot manually."
 ;;
 rollback)
  [ -f "$MODDIR/wifi-applied.txt" ] || { echo "No module-owned overrides"; exit 1; }
  while read -r f; do
   case " $FLAGS " in *" $f "*) aflags unset "$f";; *) exit 1;; esac
  done < "$MODDIR/wifi-applied.txt"
  mv "$MODDIR/wifi-applied.txt" "$MODDIR/wifi-rolled-back.txt"
  mv "$MODDIR/wifi-before.txt" "$MODDIR/wifi-before-rollback.txt"
  echo "Module-owned overrides cleared; reboot manually."
 ;;
 *) exit 2;;
esac
