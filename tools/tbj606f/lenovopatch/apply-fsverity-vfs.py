"""Add fs-verity VFS hooks to the P11 fs.h without shifting existing inode layout."""
from pathlib import Path
import re

ROOT = Path("/root/Develop/GSI-J606F")
SRC = ROOT / "kernel/linux_kernel_lenovo_tbj606f"
p = SRC / "include/linux/fs.h"
text = p.read_text()


def replace_once(old, new, label):
    global text
    if text.count(old) == 0 and text.count(new) == 1:
        print(f"already applied: {label}")
        return
    if text.count(old) != 1:
        raise SystemExit(f"{label}: expected 1 occurrence, found {text.count(old)}")
    text = text.replace(old, new, 1)
    print(f"edited fs.h: {label}")


replace_once(
    "struct fscrypt_operations;\n",
    "struct fscrypt_operations;\nstruct fsverity_info;\nstruct fsverity_operations;\n",
    "forward declarations",
)
replace_once(
    "\tatomic64_t\t\ti_sequence; /* see futex */\n#endif\n",
    "\tatomic64_t\t\ti_sequence; /* see futex */\n#ifdef CONFIG_FS_VERITY\n\tstruct fsverity_info\t*i_verity_info;\n#endif\n#endif\n",
    "inode i_verity_info after i_sequence",
)

# super_block: insert s_vop after the FS_ENCRYPTION block containing s_cop.
m = re.search(r"(const struct fscrypt_operations\s+\*s_cop;\n)(#endif\n)", text)
if not m:
    raise SystemExit("super_block s_cop anchor not found")
if "s_vop" not in text:
    insert_at = m.end()
    block = "#ifdef CONFIG_FS_VERITY\n\tconst struct fsverity_operations *s_vop;\n#endif\n"
    text = text[:insert_at] + block + text[insert_at:]
    print("edited fs.h: super_block s_vop")
else:
    print("already applied: super_block s_vop")

replace_once(
    "#define S_ENCRYPTED\t16384\t/* Encrypted file (using fs/crypto/) */\n",
    "#define S_ENCRYPTED\t16384\t/* Encrypted file (using fs/crypto/) */\n#define S_VERITY\t65536\t/* Verity file (using fs/verity/) */\n",
    "S_VERITY flag",
)
replace_once(
    "#define IS_ENCRYPTED(inode)\t((inode)->i_flags & S_ENCRYPTED)\n",
    "#define IS_ENCRYPTED(inode)\t((inode)->i_flags & S_ENCRYPTED)\n#define IS_VERITY(inode)\t((inode)->i_flags & S_VERITY)\n",
    "IS_VERITY macro",
)

p.write_text(text)
print("fs.h verity hooks applied")
