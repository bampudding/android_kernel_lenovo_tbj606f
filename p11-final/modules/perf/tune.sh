#!/system/bin/sh
MODDIR=${0%/*}
. "$MODDIR/guard.sh" || exit 1
[ "$(id -u)" = 0 ] && p11_identity && p11_services || exit 1
# Apply to existing legacy schedtune groups only; no RT scheduling or thermal changes.
# Save current boot state once. Rollback on reboot by disabling this module.
boot=$(cat /proc/sys/kernel/random/boot_id)
if [ "$(cat "$MODDIR/tune-boot" 2>/dev/null)" != "$boot" ]; then
 : > "$MODDIR/tune-before.tsv"
 printf '%s\n' "$boot" > "$MODDIR/tune-boot"
fi
node() {
 p=$1; v=$2
 [ -w "$p" ] || { echo "SKIP $p"; return; }
 old=$(cat "$p" 2>/dev/null) || return
 grep -Fq "$p	" "$MODDIR/tune-before.tsv" || printf '%s\t%s\t%s\n' "$p" "$old" "$v" >> "$MODDIR/tune-before.tsv"
 if printf '%s\n' "$v" > "$p"; then
  echo "$p: $old -> $(cat "$p")"
 else echo "FAILED $p"; fi
}
# Top-app gets an earlier frequency ramp, foreground a smaller boost; do not boost background.
node /dev/stune/top-app/schedtune.boost 15
node /dev/stune/top-app/schedtune.prefer_idle 1
node /dev/stune/foreground/schedtune.boost 5
# Preserve legacy vendor input boost frequencies. Reduce the all-core maximum-clocking tail.
for b in /sys/devices/system/cpu/cpu_boost /sys/module/cpu_boost/parameters; do
 [ -w "$b/input_boost_ms" ] || continue
 if [ "$(cat "$b/input_boost_ms")" = 400 ]; then node "$b/input_boost_ms" 150; fi
 break
done
# In Android's actual CPU groups, retain default system shares; only lower heavy compiler share.
node /dev/cpuctl/dex2oat/cpu.shares 256
# Increase foreground affinity to include the last big core; retain background separation.
if [ "$(cat /dev/cpuset/foreground/cpus)" = 0-6 ]; then node /dev/cpuset/foreground/cpus 0-7; fi
