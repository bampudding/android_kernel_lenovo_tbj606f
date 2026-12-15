#!/system/bin/sh
MODDIR=${0%/*}
. "$MODDIR/guard.sh" || exit 1
[ "$(id -u)" = 0 ] && p11_identity && p11_art || exit 1
command -v resetprop >/dev/null 2>&1 || exit 1
# Preserve compiler filters, verity, boot and foreground restore compiler properties.
# Install and background dexopt on little cores, at most two compiler workers.
for kv in dalvik.vm.dex2oat64.enabled:true dalvik.vm.background-dex2oat-threads:2 dalvik.vm.background-dex2oat-cpu-set:0,1,2,3 dalvik.vm.dex2oat-threads:2 dalvik.vm.dex2oat-cpu-set:0,1,2,3 pm.dexopt.bg-dexopt.concurrency:1; do
 p=${kv%:*}; v=${kv#*:}
 printf '%s: %s -> ' "$p" "$(getprop "$p")"
 resetprop -n "$p" "$v" && getprop "$p"
done
