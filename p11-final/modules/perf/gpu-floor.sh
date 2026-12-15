#!/system/bin/sh
MODDIR=${0%/*}
. "$MODDIR/guard.sh" || exit 1
[ "$(id -u)" = 0 ] && p11_gpu_r13 || { echo "HOLD identity"; exit 1; }
p=/sys/class/kgsl/kgsl-3d0/devfreq
[ "$(cat "$p/governor" 2>/dev/null)" = msm-adreno-tz ] || { echo "HOLD governor"; exit 1; }
[ "$(cat "$p/max_freq" 2>/dev/null)" = 950000000 ] || { echo "HOLD max/thermal constraint"; exit 1; }
case " $(cat "$p/available_frequencies" 2>/dev/null) " in
 *" 600000000 "*) ;;
 *) echo "HOLD unsupported OPP"; exit 1;;
esac
old=$(cat "$p/min_freq" 2>/dev/null) || exit 1
case "$old" in
 600000000) echo "GPU floor already 600000000"; exit 0;;
 320000000) ;;
 *) echo "HOLD unexpected floor $old"; exit 1;;
esac
[ -w "$p/min_freq" ] || { echo "HOLD read-only floor"; exit 1; }
printf '%s\n' 600000000 > "$p/min_freq" || exit 1
readback=$(cat "$p/min_freq")
if [ "$readback" = 600000000 ]; then
 echo "GPU floor $old -> $readback; max $(cat "$p/max_freq")"
else
 echo "HOLD driver/thermal rejected floor: $readback"
 exit 1
fi
