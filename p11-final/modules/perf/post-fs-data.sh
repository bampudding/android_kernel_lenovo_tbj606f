#!/system/bin/sh
MODDIR=${0%/*}
. "$MODDIR/guard.sh" || exit 1
p11_identity && p11_services || exit 0
# Use actual vendor GL renderer, leave blur algorithm/radius, screen resolution and refresh intact.
if p11_render && [ -f "$MODDIR/test-vendor-gl" ]; then
 for kv in debug.hwui.renderer:skiagl debug.sf.enable_gl_backpressure:1 debug.sf.latch_unsignaled:0 debug.sf.auto_latch_unsignaled:1; do
  p=${kv%:*}; v=${kv#*:}
  resetprop -n "$p" "$v"
  echo "$p=$(getprop "$p")"
 done > "$MODDIR/render.log" 2>&1
fi
# Correct only kernels explicitly built without userfaultfd.
if p11_art && zcat /proc/config.gz 2>/dev/null | grep -qx '# CONFIG_USERFAULTFD is not set'; then
 resetprop -n ro.dalvik.vm.enable_uffd_gc false
fi
sh "$MODDIR/art-budget.sh" > "$MODDIR/art-budget.log" 2>&1
