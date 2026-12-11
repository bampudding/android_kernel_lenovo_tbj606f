"""Integrate newest-by-judgment pieces: erofs + binder wholesale, selinux classes."""
from pathlib import Path
import re
import shutil

ROOT = Path("/root/Develop/GSI-J606F")
OURS = ROOT / "kernel/linux_kernel_lenovo_tbj606f"
THEIRS = ROOT / "recovery-work/lineage/kernel-sm6115"


def replace_dir(name):
    src = THEIRS / name
    dst = OURS / name
    shutil.rmtree(dst)
    shutil.copytree(src, dst)
    print(f"replaced {name} wholesale from lineage kernel")


def replace_file(rel):
    shutil.copy2(THEIRS / rel, OURS / rel)
    print(f"replaced {rel}")


# 1) EROFS modern runtime (incl. pcpubuf) and binder set wholesale.
replace_dir("fs/erofs")
replace_dir("drivers/android")

# 2) SELinux classmap from theirs (adds perf_event/anon_inode, cap2 perms,
#    netlink_route perms); requires capability.h macros below.
replace_file("security/selinux/include/classmap.h")

# 3) Capability numbers needed by the new classmap.
cap = OURS / "include/uapi/linux/capability.h"
text = cap.read_text()
if "CAP_CHECKPOINT_RESTORE" not in text:
    new_text, n = re.subn(
        r"^#define CAP_LAST_CAP\s+CAP_AUDIT_READ$",
        "#define CAP_PERFMON\t\t38\n"
        "#define CAP_BPF\t\t\t39\n"
        "#define CAP_CHECKPOINT_RESTORE\t40\n"
        "#define CAP_LAST_CAP\t\tCAP_CHECKPOINT_RESTORE",
        text, count=1, flags=re.M,
    )
    if n != 1:
        raise SystemExit("CAP_LAST_CAP line not found uniquely")
    cap.write_text(new_text)
    print("edited include/uapi/linux/capability.h: caps 38-40")
else:
    print("capability.h already updated")

# 4) Fragment: drop DYNAMIC_DEBUG (breaks print_hex_dump_bytes export),
#    enable EROFS per-cpu kthread decompression.
frag = OURS / "tools/tbj606f/configs/lenovopatch-p11.config"
lines = [l for l in frag.read_text().splitlines() if l.strip() != "CONFIG_DYNAMIC_DEBUG=y"]
for add in ("CONFIG_EROFS_FS_PCPU_KTHREAD=y", "CONFIG_EROFS_FS_PCPU_KTHREAD_HIPRI=y"):
    if add not in lines:
        lines.append(add)
frag.write_text("\n".join(lines) + "\n")
print("edited fragment: dyndbg off, erofs pcpu on")
print("integration done")
