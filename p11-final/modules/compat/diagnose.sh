#!/system/bin/sh
set -eu
MODDIR=${0%/*}
. "$MODDIR/guard.sh"
p11_device || exit 1
getprop ro.bootanim.set_orientation_logical_0
getprop sys.boot_completed
pm list packages -d --user 0 | grep -x package:com.google.android.as.oss || true
cmd wifi list-scan-results | awk 'NR>1 {n++} END {print "scan results:",n+0}'
cmd wifi get-country-code
getprop init.svc.wificond
getprop init.svc.wpa_supplicant
getprop init.svc.vendor.bluetooth-1-0-qti
dumpsys bluetooth_manager | grep -Ei 'enabled:|state:|crash count|time since enabled' | head -20 || true
if [ "$(id -u)" = 0 ]; then
 aflags list | grep -E 'deprecate_wificond|nl80211_proxy_enabled|wificond_to_nl80211_migration' || true
 dmesg | grep -Ei 'bt_power|bt_wcn3990|hci_uart|bluetooth.*(error|fail|timeout)|erofs.*(error|fail|boundary)' | tail -60 || true
fi
