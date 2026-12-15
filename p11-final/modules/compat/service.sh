#!/system/bin/sh
MODDIR=${0%/*}
. "$MODDIR/guard.sh" || exit 1
p11_device || exit 0
i=0
while [ "$(getprop sys.boot_completed)" != 1 ] && [ "$i" -lt 240 ]; do
 sleep 1
 i=$((i+1))
done
[ "$(getprop sys.boot_completed)" = 1 ] || exit 1
if p11_pcs; then
 sh "$MODDIR/pcs.sh" apply > "$MODDIR/pcs.log" 2>&1
fi
if p11_identity && p11_services; then
 sh "$MODDIR/identity.sh" late > "$MODDIR/identity-late.log" 2>&1
fi
