#!/system/bin/sh
set -eu
MODDIR=${0%/*}
. "$MODDIR/guard.sh"
p11_identity && p11_services || exit 1
case "${1:-status}" in
 early)
  command -v resetprop >/dev/null 2>&1 || exit 1
  # Exposed Build.* identity only, sourced from actual installed vendor.
  for key in brand manufacturer model device name; do
   value="$(getprop ro.product.vendor.$key)"
   [ -n "$value" ] || exit 1
   resetprop -n "ro.product.$key" "$value"
   [ "$(getprop ro.product.$key)" = "$value" ] || exit 1
  done
  # Preserve existing user name; this is a default, not a forced BT adapter rename.
  resetprop -n bluetooth.device.default_name 'Lenovo Tab P11'
  ;;
 late)
  [ "$(getprop sys.boot_completed)" = 1 ] || exit 1
  # Only default/generic device names; never overwrite a chosen name.
  old="$(settings get global device_name)"
  case "$old" in
   ''|null|'Generic System'|'PixelOS GSI TrebleDroid'|'Qualcomm'|'qssi'|'qssi_system_image_for_arm64'|'Lenovo P11'|'Lenovo TB-J606F')
    [ -e "$MODDIR/device-name.before" ] || printf '%s\n' "$old" > "$MODDIR/device-name.before"
    settings put global device_name 'Lenovo Tab P11'
    ;;
  esac
  ;;
 rollback)
  if [ -f "$MODDIR/device-name.before" ] && [ "$(settings get global device_name)" = 'Lenovo Tab P11' ]; then
   old="$(cat "$MODDIR/device-name.before")"
   case "$old" in null|'') settings delete global device_name;; *) settings put global device_name "$old";; esac
  fi
  rm -f "$MODDIR/device-name.before"
  echo "Disable module and reboot to revert volatile properties."
  ;;
 status)
  for key in brand manufacturer model device name; do
   printf '%s=%s (vendor=%s)\n' "$key" "$(getprop ro.product.$key)" "$(getprop ro.product.vendor.$key)"
  done
  settings get global device_name
  ;;
 *) exit 2;;
esac
