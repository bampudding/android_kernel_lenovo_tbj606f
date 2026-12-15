#!/system/bin/sh
# Existing ROM flag is enabled by default. Do not claim a new renderer.
set -eu
MODDIR=${0%/*}
. "$MODDIR/guard.sh"
[ "$(id -u)" = 0 ] && p11_device && p11_blur || exit 1
F=com.android.graphics.surfaceflinger.flags.window_blur_kawase2_preallocate_buffers
aflags list | grep 'window_blur_kawase2_preallocate_buffers' || true
settings get global disable_window_blurs
dumpsys SurfaceFlinger | grep -Ei 'blur|RenderEngine' | head -30 || true
echo "Inspect existing preallocation; leave settings unchanged. New native algorithm not built."
