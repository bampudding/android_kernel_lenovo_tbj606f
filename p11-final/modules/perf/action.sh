#!/system/bin/sh
MODDIR=${0%/*}
. "$MODDIR/guard.sh" || exit 1
p11_identity && p11_services || exit 1
sh "$MODDIR/tune.sh"
sh "$MODDIR/art-budget.sh"
echo "=== current scheduler ==="
for f in /dev/stune/top-app/schedtune.boost /dev/stune/foreground/schedtune.boost /dev/stune/top-app/schedtune.prefer_idle; do
 echo "$f=$(cat "$f" 2>/dev/null)"
done
echo "=== ART / renderer ==="
getprop | grep -E 'dex2oat-(threads|cpu-set)|debug.hwui.renderer|debug.sf.*(backpressure|latch)'
echo "=== fs-verity ==="
cat /sys/fs/f2fs/sda15/features
echo "=== root diagnostics ==="
dmesg | grep -Ei 'erofs.*(error|fail|boundary)|F2FS-fs.*(error|fail)|ksu.*execve' | tail -12

echo "=== unified blur state ==="
settings get global disable_window_blurs
dumpsys window | grep -m1 mBlurEnabled
dumpsys activity service com.android.systemui/.SystemUIService | grep -E 'supportsBlursOnWindows:|lastAppliedBlur:' | head -6
