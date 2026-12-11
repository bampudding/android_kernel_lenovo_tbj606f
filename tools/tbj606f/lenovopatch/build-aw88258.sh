#!/usr/bin/env bash
# Rebuild the recovered LenovoPatch AW88258 source against the exact P11 kernel.
# This never runs the module, plays sound, or changes the device.
set -euo pipefail
root=/root/Develop/GSI-J606F
src="$root/kernel/linux_kernel_lenovo_tbj606f"
work="$root/vendor/p11-lenovopatch-fixes"
audio="$work/amp-input/techpack/audio"
mods="$root/vendor/p11-lenovopatch-stage/rootfs/lib/modules"
kout=${1:?provide the rebuilt P11 kernel output directory}
kout=$(realpath "$kout")
tool="$root/toolchains/clang-r353983c/bin"
cross="$root/toolchains/aarch64-linux-android-4.9/bin"
export PATH="$tool:$cross:$PATH"
[ -s "$kout/Module.symvers" ]
grep -Fx 'CONFIG_MODVERSIONS=y' "$kout/.config"
grep -Fx 'CONFIG_KSU=y' "$kout/.config"

# The old kernel-lab checkout is not required. This preserved source commit
# accepts the LenovoPatch diff with zero fuzz and yields the recorded hashes.
if [ ! -d "$audio" ]; then
    archived=2e341d43fa64696ac2455a5631b58261630b7333
    [ ! -e "$work/amp-input" ]
    mkdir -p "$work/amp-input"
    git -C "$src" archive "$archived" techpack/audio | tar -xf - -C "$work/amp-input"
    diff="$root/vendor/LenovoPatch/P11/staging/logs/audio-source.diff"
    patch --dry-run --batch --fuzz=0 -d "$audio" -p1 < "$diff"
    patch --batch --fuzz=0 --no-backup-if-mismatch -d "$audio" -p1 < "$diff"
fi
c="$audio/asoc/codecs/aw88258_4pa"
printf '%s  %s\n' \
    799cf567bf1c52046031ff5985fee13786643d75352f4f6fcf30704f2f397684 "$c/aw882xx.c" \
    bf4575ad48cfd9ada0c8dc3dff2f6915b3f4df3c1ab5d33bb0abefe7496c2448 "$c/aw_calibration.c" \
    eef5215dc04c8096c4e375bd2bdae03c9b5e4df5e493b58c4afd5cddc12bae3a "$c/aw_dsp.c" |
    sha256sum -c -

umask 077
out="$kout/lenovopatch-aw88258"
[ ! -e "$out" ]
mkdir "$out"
# Build the codec only. Use the actual immutable vendor Q6 module exports
# instead of assuming the external audio branch's symvers are interchangeable.
q6_name=$(modinfo -F name "$mods/audio_q6.ko")
[ "$q6_name" = q6_dlkm ]
modprobe --show-exports "$mods/audio_q6.ko" |
    awk -v module="$q6_name" '$1 ~ /^0x[0-9a-fA-F]+$/ {printf "%s\t%s\t%s\tEXPORT_SYMBOL\n",$1,$2,module}' \
        > "$out/q6.Module.symvers"
for symbol in afe_get_topology aw_send_afe_cal_apr aw_send_afe_rx_module_enable aw_send_afe_tx_module_enable; do
    awk -v name="$symbol" '$2 == name {found=1} END {exit !found}' "$out/q6.Module.symvers"
done
cat >"$out/Kbuild" <<MAKE
src := $c
obj-m := aw88258_4pa_dlkm.o
aw88258_4pa_dlkm-y := aw882xx.o aw_calibration.o aw_device.o aw_dsp.o aw_monitor.o
ccflags-y += -I$audio/include -I$audio/include/uapi
ccflags-y += -include $audio/config/bengalautoconf.h
ccflags-y += -DANI_LITTLE_BYTE_ENDIAN -DANI_LITTLE_BIT_ENDIAN -DDOT11F_LITTLE_ENDIAN_HOST
ccflags-y += -DANI_COMPILER_TYPE_GCC -DANI_OS_TYPE_ANDROID=6 -DPTT_SOCK_SVC_ENABLE
ccflags-y += -Wall -Werror -D__linux__
MAKE
make -C "$src" O="$kout" M="$out" ARCH=arm64 CC="$tool/clang" \
    CROSS_COMPILE=aarch64-linux-android- CLANG_TRIPLE=aarch64-linux-gnu- \
    MODNAME=aw88258_4pa AUDIO_ROOT="$audio" CONFIG_AW882XX_4PA=m \
    KBUILD_EXTRA_SYMBOLS="$out/q6.Module.symvers" -j5 modules

amp="$out/aw88258_4pa_dlkm.ko"
original="$mods/audio_aw88258_4pa.ko"
test -s "$amp"
test "$(modinfo -F name "$amp")" = "$(modinfo -F name "$original")"
test "$(modinfo -F depends "$amp")" = "$(modinfo -F depends "$original")"
if [ -z "$(modinfo -F signer "$amp")" ]; then
    "$kout/scripts/sign-file" sha512 "$kout/certs/signing_key.pem" "$kout/certs/signing_key.x509" "$amp"
fi
test -n "$(modinfo -F signer "$amp")"
sha256sum "$amp"
printf 'Signed codec is linked against the rebuilt 325 kernel and vendor Q6; not loaded on P11.\n'
