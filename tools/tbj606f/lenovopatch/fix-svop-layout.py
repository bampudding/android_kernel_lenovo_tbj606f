"""Move s_vop to the tail of super_block under __GENKSYMS__ guard.

Keeps genksyms CRCs for pre-existing symbols stable so ZUI12 vendor
modules compiled against the original super_block layout still match.
"""
from pathlib import Path
import re

p = Path("/root/Develop/GSI-J606F/kernel/linux_kernel_lenovo_tbj606f/include/linux/fs.h")
text = p.read_text()

old_block = "#ifdef CONFIG_FS_VERITY\n\tconst struct fsverity_operations *s_vop;\n#endif\n"
if old_block not in text:
    raise SystemExit("existing s_vop block not found")
text = text.replace(old_block, "", 1)
print("removed mid-struct s_vop")

start = text.find("struct super_block {")
if start < 0:
    raise SystemExit("struct super_block not found")
m = re.search(r"\n\};", text[start:])
if not m:
    m = re.search(r"\n\} __randomize_layout;", text[start:])
    if not m:
        raise SystemExit("super_block closing brace not found")
    insert_at = start + m.start()
    closing = "\n} __randomize_layout;"
    replace_with = "\n#ifndef __GENKSYMS__\n#ifdef CONFIG_FS_VERITY\n\tconst struct fsverity_operations *s_vop;\n#endif\n#endif\n} __randomize_layout;"
else:
    insert_at = start + m.start()
    closing = "\n};"
    replace_with = "\n#ifndef __GENKSYMS__\n#ifdef CONFIG_FS_VERITY\n\tconst struct fsverity_operations *s_vop;\n#endif\n#endif\n};"
text = text[:insert_at] + replace_with + text[insert_at + len(closing):]
p.write_text(text)
print("s_vop moved to super_block tail under __GENKSYMS__ guard")
