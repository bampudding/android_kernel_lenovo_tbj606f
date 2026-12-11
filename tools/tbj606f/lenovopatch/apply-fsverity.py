"""Port android-4.19 fs-verity core into the P11 tree."""
from pathlib import Path
import shutil

ROOT = Path("/root/Develop/GSI-J606F")
SRC = ROOT / "kernel/linux_kernel_lenovo_tbj606f"
FETCH = ROOT / "kernel/android-common-4.19"

verity_files = [
    "Kconfig", "Makefile", "enable.c", "fsverity_private.h", "hash_algs.c",
    "init.c", "measure.c", "open.c", "signature.c", "verify.c",
]
for name in verity_files:
    src = FETCH / "fs/verity" / name
    if not src.is_file() or src.stat().st_size == 0:
        raise SystemExit(f"missing fetched verity file: {src}")
    dst = SRC / "fs/verity" / name
    if dst.exists():
        raise SystemExit(f"already exists: {dst}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    print(f"copied fs/verity/{name} ({dst.stat().st_size} bytes)")

for rel in ("include/linux/fsverity.h", "include/uapi/linux/fsverity.h"):
    src = FETCH / rel
    dst = SRC / rel
    if dst.exists():
        raise SystemExit(f"already exists: {dst}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    print(f"copied {rel} ({dst.stat().st_size} bytes)")


def edit(rel, old, new, label):
    p = SRC / rel
    text = p.read_text()
    if text.count(old) == 0 and text.count(new) == 1:
        print(f"already applied {rel}: {label}")
        return
    if text.count(old) != 1:
        raise SystemExit(f"{label}: expected 1 occurrence in {rel}, found {text.count(old)}")
    p.write_text(text.replace(old, new, 1))
    print(f"edited {rel}: {label}")


edit("fs/Kconfig",
     'source "fs/notify/Kconfig"\n',
     'source "fs/notify/Kconfig"\n\nsource "fs/verity/Kconfig"\n',
     "fs Kconfig verity source")

# fs/Makefile: add verity object line next to the notify/posix_acl area.
mk = SRC / "fs/Makefile"
mk_text = mk.read_text()
if "verity/" not in mk_text:
    anchor = "obj-$(CONFIG_FS_NOTIFY)\t\t+= notify/\n"
    if mk_text.count(anchor) != 1:
        # fall back to appending near the end of the obj list before the last lines
        lines = mk_text.splitlines(keepends=True)
        insert_at = None
        for i, line in enumerate(lines):
            if line.startswith("obj-$(CONFIG_"):
                insert_at = i
        if insert_at is None:
            raise SystemExit("fs/Makefile: no obj- anchor found")
        lines.insert(insert_at, "obj-$(CONFIG_FS_VERITY)\t\t+= verity/\n")
        mk.write_text("".join(lines))
    else:
        mk.write_text(mk_text.replace(anchor, anchor + "obj-$(CONFIG_FS_VERITY)\t\t+= verity/\n", 1))
    print("edited fs/Makefile: verity")
else:
    print("already applied fs/Makefile: verity")

frag = SRC / "tools/tbj606f/configs/lenovopatch-p11.config"
body = frag.read_text()
adds = []
for sym in ("CONFIG_FS_VERITY=y", "CONFIG_FS_VERITY_BUILTIN_SIGNATURES=y"):
    if sym not in body:
        adds.append(sym)
if adds:
    frag.write_text(body.rstrip("\n") + "\n" + "\n".join(adds) + "\n")
    print(f"edited fragment: {adds}")
print("fs-verity port applied")
