#!/system/bin/sh
MODDIR=${0%/*}
. "$MODDIR/guard.sh" || exit 1
p11_device && p11_services || exit 0
command -v resetprop >/dev/null 2>&1 || exit 1
sh "$MODDIR/identity.sh" early > "$MODDIR/identity-early.log" 2>&1
if p11_animation; then
 resetprop -n ro.bootanim.set_orientation_logical_0 ORIENTATION_90
 getprop ro.bootanim.set_orientation_logical_0 > "$MODDIR/orientation.log"
fi
