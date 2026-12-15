#!/system/bin/sh
# Hardware-focused read-only collection; no MAC/SSID data or firmware contents.
set -eu
MODDIR=${0%/*}
. "$MODDIR/guard.sh"
p11_device || exit 1
[ "$(id -u)" = 0 ] || exit 1
echo "=== firmware mount and UART ==="
grep -E ' /vendor/(bt_firmware|firmware_mnt) | /mnt/vendor/persist ' /proc/mounts || true
for p in /dev/ttyHS0 /dev/ttyHS2 /sys/module/bluetooth_power/parameters/power /vendor/bt_firmware/image/tpbtfw00.tlv /vendor/bt_firmware/image/tpnv00.bin; do
 ls -ldZ "$p" 2>/dev/null || echo "Missing: $p"
done
getprop persist.vendor.qcom.bluetooth.soc
getprop init.svc.vendor.bluetooth-1-0-qti
echo "=== actual HAL registrations ==="
lshal 2>/dev/null | grep -E 'android.hardware.(bluetooth@1.0::IBluetoothHci|wifi@)' || true
echo "=== kernel radio errors ==="
dmesg | grep -Ei 'bt_power|bt_wcn3990|ttyHS|hci_uart|wlan.*(error|fail|timeout)|regulatory' | tail -100 || true
echo "=== Wi-Fi flags and result count ==="
aflags list | grep -E 'deprecate_wificond|nl80211_proxy_enabled|wificond_to_nl80211_migration' || true
cmd wifi list-scan-results | awk 'NR>1 {n++} END {print "scan results:",n+0}'
cmd wifi get-country-code
