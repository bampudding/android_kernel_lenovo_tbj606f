"""Move attach/detach_page_private from mm.h to pagemap.h (after get_page decls)."""
from pathlib import Path

ROOT = Path("/root/Develop/GSI-J606F")
SRC = ROOT / "kernel/linux_kernel_lenovo_tbj606f"

mm = SRC / "include/linux/mm.h"
text = mm.read_text()
start = text.find("\n/**\n * attach_page_private")
if start < 0:
    raise SystemExit("helpers not found in mm.h")
ret = text.find("return data;", start)
end = text.find("\n}\n", ret)
if end < 0:
    raise SystemExit("detach helper end not found")
helpers = text[start:end + 3]
text = text[:start] + text[end + 3:]
mm.write_text(text)
print(f"removed helpers from mm.h ({len(helpers)} chars)")

pm = SRC / "include/linux/pagemap.h"
text = pm.read_text()
if "attach_page_private" in text:
    print("already in pagemap.h")
else:
    idx = text.rfind("#endif")
    if idx < 0:
        raise SystemExit("pagemap.h final #endif not found")
    text = text[:idx] + helpers.lstrip("\n") + text[idx:]
    pm.write_text(text)
    print("inserted helpers into pagemap.h")
print("done")
