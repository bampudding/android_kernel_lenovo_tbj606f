#!/system/bin/sh
MODDIR=${0%/*}
. "$MODDIR/guard.sh" || exit 1
p11_identity && p11_services || exit 0
i=0
while [ "$(getprop sys.boot_completed)" != 1 ] && [ "$i" -lt 240 ]; do sleep 1; i=$((i+1)); done
[ "$(getprop sys.boot_completed)" = 1 ] || exit 1
# Existing vendor script runs after boot_completed; wait for it to finish.
i=0
while [ "$(getprop init.svc.p11-lenovopatch)" = running ] && [ "$i" -lt 20 ]; do sleep 1; i=$((i+1)); done
sleep 2
sh "$MODDIR/tune.sh" > "$MODDIR/tune.log" 2>&1
sh "$MODDIR/art-budget.sh" >> "$MODDIR/art-budget.log" 2>&1

# One-shot after vendor boot policy; never re-force on thermal or vendor changes.
sh "$MODDIR/gpu-floor.sh" > "$MODDIR/gpu-floor.log" 2>&1
