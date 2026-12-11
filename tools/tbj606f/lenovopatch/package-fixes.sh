#!/usr/bin/env bash
# Package the P11 boot/vendor candidates without accessing a device.
set -euo pipefail
root=/root/Develop/GSI-J606F
src="$root/kernel/linux_kernel_lenovo_tbj606f"
tools="$src/tools/tbj606f/lenovopatch"
kout="$root/kernel/build-p11-lenovopatch-fixes"
original="$root/vendor/p11-lenovopatch-stage"
stage="$root/vendor/p11-lenovopatch-fixes"
amp="$kout/lenovopatch-aw88258/aw88258_4pa_dlkm.ko"
avb="$original/avbtool.py"
template="$root/kernel/release-ksunext/boot-4.19.325-docker-ksunext325.img"
part=796917760
salt=616a73b7c78e066cca317fc87a17549562a2593f1d3bd6f959a9c69c20c8bff4
raw="$stage/vendor-4.19.325-p11-lenovopatch-fixes.raw.img"
sparse="$stage/vendor-4.19.325-p11-lenovopatch-fixes.img"
art="$kout/artifacts"
boot="$art/boot-4.19.325-p11-lenovopatch-fixes-ksunext.img"
sha256sum -c <<HASH
e5a664a38db623da00f080219bc0ee60a640a9dc4a872803616fae4938ac749b  $avb
8123796e88f37482a504f40d961d7b1665a36c8991c1ef8ef9eeb35ff6c4edcc  $template
HASH
grep -Fx 'CONFIG_TBJ606F_BATTERY_RECOVERY=y' "$kout/.config"
grep -Fx 'CONFIG_CPU_FREQ_DEFAULT_GOV_SCHEDUTIL=y' "$kout/.config"
grep -Fx '# CONFIG_CPU_FREQ_DEFAULT_GOV_PERFORMANCE is not set' "$kout/.config"
[ ! -e "$raw" ] && [ ! -e "$sparse" ] && [ ! -e "$boot" ]

python3 "$tools/verify-codec.py" "$kout" "$original/rootfs" "$amp"
cat "$amp" >"$stage/rootfs/lib/modules/audio_aw88258_4pa.ko"

umask 077
verify=$(mktemp -d "$stage/verify.XXXXXX")
trap 'rm -rf -- "$verify"' EXIT
mkdir "$verify/tree" "$verify/raw" "$verify/sparse"
mkdir -p "$art"
SOURCE_DATE_EPOCH=1234567890 mkfs.erofs -b4096 -zlz4hc -C4096 \
    -U 85cdc3ad-bdb8-47e7-bddf-19b305bba1b4 --preserve-mtime --mkfs-time \
    "$raw" "$stage/rootfs" >"$stage/mkfs.log" 2>&1 || { tail -40 "$stage/mkfs.log"; exit 1; }
python3 "$avb" add_hashtree_footer --image "$raw" --partition_name vendor \
    --partition_size "$part" --hash_algorithm sha256 --salt "$salt" --do_not_generate_fec
ln -- "$raw" "$verify/raw/vendor.img"
python3 "$avb" verify_image --image "$verify/raw/vendor.img"
python3 "$tools/pack-sparse.py" "$raw" "$sparse" "$part"
[ "$(stat -c %s "$sparse")" -lt 536870912 ]
ln -- "$sparse" "$verify/sparse/vendor.img"
python3 "$avb" verify_image --image "$verify/sparse/vendor.img"
fsck.erofs --extract="$verify/tree" --preserve --xattrs "$raw"

python3 - "$original/rootfs" "$stage/rootfs" "$verify/tree" <<'PY'
from pathlib import Path
import hashlib
import os
import sys

def files(root):
    result = {}
    for p in root.rglob("*"):
        st = p.lstat()
        name = p.relative_to(root).as_posix()
        xattrs = sorted((key, os.getxattr(p, key, follow_symlinks=False))
                        for key in os.listxattr(p, follow_symlinks=False))
        if p.is_symlink():
            content = os.readlink(p)
        elif p.is_file():
            with p.open("rb") as f:
                content = hashlib.file_digest(f, "sha256").hexdigest()
        else:
            content = None
        result[name] = (st.st_uid, st.st_gid, st.st_mode, xattrs, content)
    return result

old, staged, output = [files(Path(x)) for x in sys.argv[1:]]
expected = {"build.prop", "etc/audio_policy_configuration.xml",
            "etc/audio/audio_policy_configuration.xml", "lib/modules/audio_aw88258_4pa.ko"}
assert old.keys() == staged.keys() == output.keys()
changed = {k for k in staged if old[k] != staged[k]}
if changed != expected or any(old[k][:-1] != staged[k][:-1] for k in changed):
    raise SystemExit(f"Unexpected file changes or changed metadata: {changed}")
different = [k for k in staged if staged[k] != output[k]]
if different:
    raise SystemExit(f"Vendor round-trip produced {len(different)} differences: {different[:10]}")
print(f"{len(output)} vendor entries round-tripped; only the intended four files differ from the previous candidate")
PY

"$src/tools/tbj606f/repack-boot.sh" "$template" "$kout/arch/arm64/boot/Image" "$boot" "$src/tools/tbj606f"
unpack="$src/tools/tbj606f/unpack_bootimg.py"
python3 "$unpack" --boot_img "$template" --out "$verify/old-boot" >"$verify/old-boot.txt"
python3 "$unpack" --boot_img "$boot" --out "$verify/new-boot" >"$verify/new-boot.txt"
cmp "$verify/old-boot/ramdisk" "$verify/new-boot/ramdisk"
cmp "$verify/old-boot/dtb" "$verify/new-boot/dtb"
diff -u <(grep -v '^kernel_size:' "$verify/old-boot.txt") <(grep -v '^kernel_size:' "$verify/new-boot.txt")
printf 'Boot ramdisk, embedded DTB and non-size header fields unchanged.\n'
sha256sum "$boot" "$sparse" "$kout/.config" "$kout/Module.symvers" | tee "$art/SHA256SUMS.txt"
