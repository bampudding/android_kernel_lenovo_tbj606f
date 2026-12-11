from pathlib import Path
import hashlib
import os
import stat
import subprocess
import sys


project = Path("/root/Develop/GSI-J606F")
stage = project / "vendor/p11-lenovopatch-stage"
baseline = stage / "baseline"
target = stage / "rootfs"
profile = Path(sys.argv[1])
reference = project / "vendor/LenovoPatch"
vendor_overlay = reference / "P11/APatch/modules/p11_device/system/vendor"
ref_commit = subprocess.check_output(
    ["git", "-C", str(reference), "rev-parse", "--short", "HEAD"], text=True
).strip()
if not baseline.is_dir() or target.exists():
    raise SystemExit("Need the baseline extraction and an unused vendor staging target")

known = {
    "etc/fstab.default",
    "etc/fstab.emmc",
    "etc/fstab.qcom",
    "usr/idc/NVTCapacitiveTouchScreen.idc",
}
for rel in known:
    before, after = (baseline / rel).read_bytes(), (vendor_overlay / rel).read_bytes()
    if rel.startswith("etc/fstab"):
        expected = b"zramsize=4294967296"
        if before.count(expected) != 1 or before.replace(expected, b"zramsize=6442450944") != after:
            raise RuntimeError(f"{rel} is not the expected zRAM-only diff")
    elif b"touch.pressure.scale = 0.005" not in after:
        raise RuntimeError("Unexpected Novatek overlay")

init = "etc/init/hw/init.qcom.rc"
before = (baseline / init).read_bytes()
stock_service = b"service qcom-post-boot /vendor/bin/init.qcom.post_boot.sh\n"
if before.count(stock_service) != 1:
    raise RuntimeError("Unexpected vendor post-boot service declaration")
exec_rel = "bin/init.p11.lenovopatch.post_boot.sh"
if (baseline / exec_rel).exists():
    raise RuntimeError("P11 vendor post-boot name already exists")
stock_script = baseline / "bin/init.qcom.post_boot.sh"

# Use cp -a rather than Python copytree: preserve ownership, hardlinks and
# the SELinux xattrs of the unpacked vendor image.
subprocess.run(["cp", "-a", str(baseline), str(target)], check=True)
for rel in known:
    (target / rel).write_bytes((vendor_overlay / rel).read_bytes())

dest = target / exec_rel
dest.write_bytes(profile.read_bytes())
old_mode = stock_script.stat()
os.chown(dest, old_mode.st_uid, old_mode.st_gid)
for name in os.listxattr(stock_script):
    os.setxattr(dest, name, os.getxattr(stock_script, name))
dest.chmod(0o755)
assert os.getxattr(dest, "security.selinux").rstrip(b"\0") == b"u:object_r:vendor_qti_init_shell_exec:s0"
os.utime(dest, ns=(old_mode.st_atime_ns, old_mode.st_mtime_ns))
(target / init).write_bytes(before.replace(stock_service, f"service qcom-post-boot /vendor/{exec_rel}\n".encode()))


def manifest(root):
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root).as_posix()
        mode = p.lstat()
        xattrs = tuple(sorted((k, os.getxattr(p, k, follow_symlinks=False))
                              for k in os.listxattr(p, follow_symlinks=False)))
        content = None
        if p.is_file() and not p.is_symlink():
            with p.open("rb") as f:
                content = hashlib.file_digest(f, "sha256").hexdigest()
        elif p.is_symlink():
            content = os.readlink(p)
        yield rel, (mode.st_mode, mode.st_uid, mode.st_gid, xattrs, content)


original, updated = dict(manifest(baseline)), dict(manifest(target))
expected_changed = known | {init, exec_rel}
actual = {k for k in original.keys() | updated.keys() if original.get(k) != updated.get(k)}
if actual != expected_changed:
    raise RuntimeError(f"Unexpected vendor changes: {sorted(actual ^ expected_changed)}")
for rel in actual - {exec_rel}:
    if original[rel][:-1] != updated[rel][:-1]:
        raise RuntimeError(f"Unexpected mode/owner/xattr difference: {rel}")
assert stat.S_IMODE(dest.stat().st_mode) == 0o755
assert not any(term in dest.read_bytes().lower()
               for term in (b"echo performance", b"/class/kgsl", b"gpubw"))
print(f"LenovoPatch {ref_commit}: exact expected payload diff; all other vendor files and labels preserved")
for rel in sorted(actual):
    print(rel, updated[rel][-1])
