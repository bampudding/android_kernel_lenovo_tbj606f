#!/usr/bin/env bash
# Regenerate only the P11 boot image and the vendor profile + signed codec.
set -euo pipefail
r=/root/Develop/GSI-J606F
src="$r/kernel/linux_kernel_lenovo_tbj606f"
tools="$src/tools/tbj606f/lenovopatch"
kout="$r/kernel/build-p11-lenovopatch-boost-zram"
bootbase="$r/kernel/build-p11-lenovopatch-fixes/artifacts/boot-4.19.325-p11-lenovopatch-fixes-ksunext.img"
old="$r/vendor/p11-lenovopatch-fixes/rootfs"
stage="$r/vendor/p11-lenovopatch-boost-zram"
oldvendor="$r/vendor/p11-lenovopatch-fixes/vendor-4.19.325-p11-lenovopatch-fixes.img"
avb="$r/vendor/p11-lenovopatch-stage/avbtool.py"
raw="$stage/vendor-4.19.325-p11-boost-zram.raw.img"
sparse="$stage/vendor-4.19.325-p11-boost-zram.img"
art="$kout/artifacts"
boot="$art/boot-4.19.325-p11-boost-zram-ksunext.img"
amp="$kout/lenovopatch-aw88258/aw88258_4pa_dlkm.ko"
profile="bin/init.p11.lenovopatch.post_boot.sh"
module="lib/modules/audio_aw88258_4pa.ko"

sha256sum -c <<HASH
e5a664a38db623da00f080219bc0ee60a640a9dc4a872803616fae4938ac749b  $avb
56ec2b700854e79259a5eda15024029d9ef6da15d3e55b05f769f95e7a5a2f40  $bootbase
f9517bdfb73336d1a3a4ee984d60dbcad778ca24d9272c33de3dd89beaf177e8  $oldvendor
HASH
for config in CONFIG_TBJ606F_INPUT_BOOST_400MS=y CONFIG_TBJ606F_ZRAM_LZ4_DEFAULT=y \
              CONFIG_INCREASE_MAXIMUM_SWAPPINESS=y CONFIG_CPU_FREQ_DEFAULT_GOV_SCHEDUTIL=y; do
    grep -Fx "$config" "$kout/.config"
done
grep -Fx '# CONFIG_CPU_FREQ_DEFAULT_GOV_PERFORMANCE is not set' "$kout/.config"
[ ! -e "$stage" ] && [ ! -e "$boot" ]
python3 "$tools/verify-codec.py" "$kout" "$old" "$amp"

umask 077
mkdir "$stage"
cp -a -- "$old" "$stage/rootfs"
cat "$tools/p11-post-boot.sh" >"$stage/rootfs/$profile"
cat "$amp" >"$stage/rootfs/$module"
[ "$(stat -c %a "$stage/rootfs/$profile")" = 755 ]
grep -F 'write_node "$boost/input_boost_ms" 400' "$stage/rootfs/$profile"
grep -F 'swappiness:130 ' "$stage/rootfs/$profile"

verify=$(mktemp -d "$stage/verify.XXXXXX")
trap 'rm -rf -- "$verify"' EXIT
mkdir "$verify/tree" "$verify/raw" "$verify/sparse"
mkdir -p "$art"
SOURCE_DATE_EPOCH=1234567890 mkfs.erofs -b4096 -zlz4hc -C4096 \
    -U 85cdc3ad-bdb8-47e7-bddf-19b305bba1b4 --preserve-mtime --mkfs-time \
    "$raw" "$stage/rootfs" >"$stage/mkfs.log" 2>&1 || { tail -40 "$stage/mkfs.log"; exit 1; }
python3 "$avb" add_hashtree_footer --image "$raw" --partition_name vendor \
    --partition_size 796917760 --hash_algorithm sha256 \
    --salt 616a73b7c78e066cca317fc87a17549562a2593f1d3bd6f959a9c69c20c8bff4 --do_not_generate_fec
ln -- "$raw" "$verify/raw/vendor.img"
python3 "$avb" verify_image --image "$verify/raw/vendor.img"
python3 "$tools/pack-sparse.py" "$raw" "$sparse" 796917760
[ "$(stat -c %s "$sparse")" -lt 536870912 ]
ln -- "$sparse" "$verify/sparse/vendor.img"
python3 "$avb" verify_image --image "$verify/sparse/vendor.img"
fsck.erofs --extract="$verify/tree" --preserve --xattrs "$raw"

python3 - "$old" "$stage/rootfs" "$verify/tree" "$profile" "$module" <<'PY'
import hashlib
import os
from pathlib import Path
import sys


def snapshot(root):
    state = {}
    for p in root.rglob("*"):
        st = p.lstat()
        xattrs = sorted((key, os.getxattr(p, key, follow_symlinks=False))
                        for key in os.listxattr(p, follow_symlinks=False))
        payload = None
        if p.is_symlink():
            payload = os.readlink(p)
        elif p.is_file():
            with p.open("rb") as f:
                payload = hashlib.file_digest(f, "sha256").hexdigest()
        state[p.relative_to(root).as_posix()] = (st.st_mode, st.st_uid, st.st_gid, xattrs, payload)
    return state


old, new, extracted = [snapshot(Path(p)) for p in sys.argv[1:4]]
changes = {k for k in old.keys() | new.keys() if old.get(k) != new.get(k)}
if changes != set(sys.argv[4:]) or any(old[k][:-1] != new[k][:-1] for k in changes):
    raise SystemExit(f"Unexpected vendor changes: {sorted(changes)}")
bad = sorted(k for k in new.keys() | extracted.keys() if new.get(k) != extracted.get(k))
if bad:
    raise SystemExit(f"EROFS re-extraction mismatch in {len(bad)} entries: {bad[:10]}")
print(f"Verified {len(extracted)} vendor entries; only the profile and signed codec payload changed")
PY

"$src/tools/tbj606f/repack-boot.sh" "$bootbase" "$kout/arch/arm64/boot/Image" "$boot" "$src/tools/tbj606f"
unpack="$src/tools/tbj606f/unpack_bootimg.py"
python3 "$unpack" --boot_img "$bootbase" --out "$verify/old-boot" >"$verify/old-boot.txt"
python3 "$unpack" --boot_img "$boot" --out "$verify/new-boot" >"$verify/new-boot.txt"
cmp "$verify/old-boot/ramdisk" "$verify/new-boot/ramdisk"
cmp "$verify/old-boot/dtb" "$verify/new-boot/dtb"
diff -u <(grep -v '^kernel_size:' "$verify/old-boot.txt") <(grep -v '^kernel_size:' "$verify/new-boot.txt")
printf 'Boot metadata, ramdisk and embedded DTB unchanged.\n'
sha256sum "$boot" "$sparse" "$kout/.config" "$kout/Module.symvers" | tee "$art/SHA256SUMS.txt"
