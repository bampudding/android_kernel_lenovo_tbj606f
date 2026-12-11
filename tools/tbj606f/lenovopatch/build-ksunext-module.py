"""Build the P11 device module for KernelSU-Next from LenovoPatch sources."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

ROOT = Path("/root/Develop/GSI-J606F")
LP = ROOT / "vendor/LenovoPatch"
P11 = LP / "P11/APatch/modules/p11_device"
SHARED = LP / "Shared/APatch/modules/lineage_google"
STAGE = ROOT / "vendor/p11-ksunext-module/rootfs"
OUT = ROOT / "vendor/p11-ksunext-module/p11_device_ksunext.zip"

RP_DISCOVERY = """RESETPROP=
for _rp in "$(command -v resetprop 2>/dev/null)" /data/adb/ksu/bin/resetprop /data/adb/ap/bin/resetprop /system/bin/resetprop; do
  if [ -n "$_rp" ] && [ -x "$_rp" ]; then RESETPROP=$_rp; break; fi
done
rp() { if [ -n "$RESETPROP" ]; then "$RESETPROP" -n "$@"; else setprop "$@"; fi; }
"""
OLD_RP_BIN = "resetprop_bin=/data/adb/ap/bin/resetprop\n[ -x \"$resetprop_bin\" ] || resetprop_bin=resetprop\n"


def must_replace(text, old, new, label):
    if text.count(old) != 1:
        raise SystemExit(f"{label}: expected one occurrence, found {text.count(old)}")
    return text.replace(old, new, 1)


def slice_replace(text, start_marker, end_marker, replacement, label):
    start, end = text.find(start_marker), text.find(end_marker)
    if start < 0 or end < 0 or end <= start:
        raise SystemExit(f"{label}: markers not found")
    return text[:start] + replacement + text[end:]


def transform_post_fs_data(text):
    text = must_replace(text, OLD_RP_BIN, RP_DISCOVERY, "post-fs-data resetprop discovery")
    n = text.count('"$resetprop_bin" -n ')
    if n < 10:
        raise SystemExit(f"post-fs-data: only {n} resetprop calls rewritten")
    text = text.replace('"$resetprop_bin" -n ', "rp ")
    marker = "# Early 6GB LZ4 zRAM initialization"
    if text.count(marker) != 1:
        raise SystemExit("post-fs-data zRAM block not found once")
    head = text[:text.index(marker)]
    text = head + """# 6GB zRAM defaults to LZ4 in this kernel and is sized by vendor fstab.
# Initialize here only when swap is not active yet (post-fs-data stage);
# never reset an active swap device.
if [ -e /dev/block/zram0 ] && ! grep -q '^/dev/block/zram0' /proc/swaps 2>/dev/null; then
  echo lz4 > /sys/block/zram0/comp_algorithm 2>/dev/null || true
  echo 6442450944 > /sys/block/zram0/disksize 2>/dev/null || true
  /system/bin/mkswap /dev/block/zram0 2>/dev/null || true
  /system/bin/swapon /dev/block/zram0 -p 32767 2>/dev/null || true
fi
"""
    return text


def transform_system_tweaks(text):
    text = must_replace(text, OLD_RP_BIN, RP_DISCOVERY, "system-tweaks resetprop discovery")
    n = text.count('"$resetprop_bin" -n ')
    if n != 6:
        raise SystemExit(f"system-tweaks: expected 6 resetprop calls, found {n}")
    text = text.replace('"$resetprop_bin" -n ', "rp ")
    text = slice_replace(
        text,
        "# Adreno 610 GPU & GPU Memory Bus Frequency/Responsiveness Boost",
        "# Touch IRQ & Input Boost Latency Tuning",
        "# Adreno GPU tuning intentionally excluded; stock/vendor GPU defaults remain.\n\n",
        "GPU block",
    )
    text = must_replace(
        text,
        "echo 80 > /sys/devices/system/cpu/cpu_boost/input_boost_ms 2>/dev/null || true",
        "echo 400 > /sys/devices/system/cpu/cpu_boost/input_boost_ms 2>/dev/null || true",
        "input boost duration",
    )
    start = text.find("# 3. High-speed zRAM setup")
    end = text.find("echo 100 > /proc/sys/vm/swappiness")
    if start < 0 or end < 0 or end <= start:
        raise SystemExit("zRAM block markers not found")
    text = text[:start] + ("# zRAM codec/size come from the kernel default (LZ4) and vendor fstab;\n"
                            "# do not reset an active swap device here.\n") + text[end:]
    text = must_replace(
        text,
        "echo 100 > /proc/sys/vm/swappiness 2>/dev/null || true",
        "echo 130 > /proc/sys/vm/swappiness 2>/dev/null || true",
        "swappiness",
    )
    marker = "# Dynamic Charging-Aware CPU Governor Daemon"
    if text.count(marker) != 1:
        raise SystemExit("charging daemon marker not found once")
    text = text[:text.index(marker)] + "# Charging-time performance governor intentionally excluded.\n"
    if "echo performance" in text or "scaling_governor" in text and "performance" in text:
        # schedutil writes are fine; a literal performance governor write is not.
        if "echo performance >" in text:
            raise SystemExit("performance governor forcing remains")
    return text


def transform_customize(text):
    return must_replace(
        text,
        '[ "$APATCH" = true ] || abort "Install with APatch Manager"',
        '[ "$KSU" = true ] || [ "$APATCH" = true ] || abort "Install with KernelSU-Next Manager"',
        "customize guard",
    )


SERVICE = """#!/system/bin/sh
MODDIR=${0%/*}
[ "$(getprop ro.product.device)" = "J606F" ] || exit 0
[ "$(getprop ro.build.version.sdk)" = 36 ] || exit 0
export DEVICE_MODULE_ROOT="$MODDIR"

# Merged from the former APatch boot-completed cleanup: remove only
# superseded, explicitly disabled legacy module directories (never this one).
for _root in /data/adb/modules /data/adb/modules_update; do
  for _id in p11-hwui-opengl p11-tablet-identity p11_lineage_google_apps; do
    _old=$_root/$_id
    [ -d "$_old" ] && [ ! -L "$_old" ] && [ -f "$_old/disable" ] || continue
    [ "$(sed -n 's/^id=//p' "$_old/module.prop")" = "$_id" ] || continue
    rm -rf "$_old"
  done
done

sh "$MODDIR/common/hwui-service.sh"
sh "$MODDIR/common/google-service.sh" &
sh "$MODDIR/system-tweaks.sh" &
"""


def main():
    if STAGE.exists():
        raise SystemExit(f"Staging already exists: {STAGE}")
    if OUT.exists():
        raise SystemExit(f"Output already exists: {OUT}")
    STAGE.mkdir(parents=True)
    (STAGE / "common").mkdir()
    missing_payload = []

    # Shared lineage_google system tree first (canonical for product files).
    shared_system = SHARED / "system"
    for src in sorted(shared_system.rglob("*")):
        if src.is_file():
            dst = STAGE / "system" / src.relative_to(shared_system)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)

    # Payload-mapped files (fonts and APKs), including assets-only fonts.
    payload = json.loads((SHARED / "payload.json").read_text())
    for target, source in payload.items():
        src = SHARED / source
        if not src.is_file():
            missing_payload.append(target)
            continue
        dst = STAGE / target
        dst.parent.mkdir(parents=True, exist_ok=True)
        if not dst.exists():
            shutil.copy2(src, dst)

    # Device-specific tree; shared product files win on overlap, Adreno excluded.
    for src in sorted((P11 / "system").rglob("*")):
        if not src.is_file():
            continue
        rel = src.relative_to(P11 / "system").as_posix()
        if rel == "vendor/lib64/hw/vulkan.adreno.so":
            continue
        dst = STAGE / "system" / rel
        if dst.exists() and rel.startswith("product/"):
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)

    # Scripts and metadata.
    def write(rel, content):
        p = STAGE / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
        return p

    prop = (P11 / "module.prop").read_text()
    prop = must_replace(
        prop,
        "description=Unified device, GSI and Google integration; GPU drivers remain separate.",
        "description=Unified device, GSI and Google integration for KernelSU-Next; GPU drivers remain separate.",
        "module.prop description",
    )
    write("module.prop", prop)
    write("customize.sh", transform_customize((P11 / "customize.sh").read_text()))
    write("post-fs-data.sh", transform_post_fs_data((P11 / "post-fs-data.sh").read_text()))
    write("service.sh", SERVICE)
    write("system-tweaks.sh", transform_system_tweaks((P11 / "system-tweaks.sh").read_text()))
    write("system.prop", (P11 / "system.prop").read_text())
    write("uninstall.sh", (P11 / "uninstall.sh").read_text())
    write("common/hwui-service.sh", (P11 / "common/hwui-service.sh").read_text())
    write("common/sync-to-device.sh", (P11 / "common/sync-to-device.sh").read_text())

    cfg = json.loads((P11 / "google-config.json").read_text())
    for template_name, out_name in (
        ("google-service.sh.in", "common/google-service.sh"),
        ("google-uninstall.sh.in", "common/google-uninstall.sh"),
    ):
        body = (SHARED / "templates/common" / template_name).read_text()
        body = body.replace("@PRODUCT@", cfg["PRODUCT"]).replace("@GOOGLE_TAG@", cfg["GOOGLE_TAG"])
        if "@" in body and "GOOGLE" in body:
            raise SystemExit(f"Unsubstituted placeholder remains in {out_name}")
        write(out_name, body)

    script_files = sorted(p for p in STAGE.rglob("*.sh"))
    for p in script_files:
        subprocess.run(["sh", "-n", str(p)], check=True)
        p.chmod(0o755)

    tweaks = (STAGE / "system-tweaks.sh").read_text()
    if "echo performance >" in tweaks or "/sys/class/kgsl" in tweaks:
        raise SystemExit("Excluded GPU/performance-governor content remains in system-tweaks.sh")
    if (STAGE / "system/vendor/lib64/hw/vulkan.adreno.so").exists():
        raise SystemExit("Excluded Adreno Vulkan payload present")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in sorted(STAGE.rglob("*")):
            if p.is_dir():
                continue
            arc = p.relative_to(STAGE).as_posix()
            info = zipfile.ZipInfo(arc)
            mode = 0o755 if arc.endswith(".sh") else 0o644
            info.external_attr = (mode & 0xFFFF) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, p.read_bytes())
        z.writestr("META-INF/com/google/android/updater-script", "#MAGISK\n")

    digest = hashlib.file_digest(OUT.open("rb"), "sha256").hexdigest()
    manifest = {
        "state": "built_not_installed",
        "module_id": "p11_device",
        "zip": {"path": str(OUT.relative_to(ROOT)), "bytes": OUT.stat().st_size, "sha256": digest},
        "missing_payload": missing_payload,
        "excluded": ["system/vendor/lib64/hw/vulkan.adreno.so", "charging performance governor", "Adreno GPU tweaks in system-tweaks.sh"],
        "scripts_syntax_checked": len(script_files),
    }
    manifest_path = OUT.parent / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
