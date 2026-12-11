"""Add sched/page-private helpers the modern EROFS runtime needs."""
from pathlib import Path
import re

ROOT = Path("/root/Develop/GSI-J606F")
SRC = ROOT / "kernel/linux_kernel_lenovo_tbj606f"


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


edit("include/linux/sched.h",
     "extern int sched_setattr_nocheck(struct task_struct *, const struct sched_attr *);\n",
     "extern int sched_setattr_nocheck(struct task_struct *, const struct sched_attr *);\n"
     "extern int sched_set_fifo_low(struct task_struct *p);\n"
     "extern int sched_set_normal(struct task_struct *p, int nice);\n",
     "sched_fifo_low/normal decls")

edit("kernel/sched/core.c",
     "static int\ndo_sched_setscheduler(pid_t pid, int policy, struct sched_param __user *param)\n",
     """int sched_set_fifo_low(struct task_struct *p)
{
	struct sched_param sp = { .sched_priority = 1 };
	return sched_setscheduler_nocheck(p, SCHED_FIFO, &sp);
}
EXPORT_SYMBOL_GPL(sched_set_fifo_low);

int sched_set_normal(struct task_struct *p, int nice)
{
	struct sched_attr attr = {
		.sched_policy = SCHED_NORMAL,
		.sched_nice = nice,
	};
	return sched_setattr_nocheck(p, &attr);
}
EXPORT_SYMBOL_GPL(sched_set_normal);

static int
do_sched_setscheduler(pid_t pid, int policy, struct sched_param __user *param)
""", "sched_fifo_low/normal impls")

# mm.h: page_private/set_page_private are macros there in this tree.
mm = SRC / "include/linux/mm.h"
text = mm.read_text()
if "attach_page_private" not in text:
    anchor = "#define set_page_private(page, v)\t((page)->private = (v))\n"
    if text.count(anchor) != 1:
        raise SystemExit(f"set_page_private define not found uniquely: {text.count(anchor)}")
    helpers = '''
/**
 * attach_page_private - Attach private data to a page.
 * @page: Page to attach data to.
 * @data: Data to attach to page.
 *
 * Attaching private data to a page increments the page's reference count.
 * The data must be detached before the page will be freed.
 */
static inline void attach_page_private(struct page *page, void *data)
{
	get_page(page);
	set_page_private(page, (unsigned long)data);
	SetPagePrivate(page);
}

/**
 * detach_page_private - Detach private data from a page.
 * @page: Page to detach data from.
 *
 * Removes the data that was previously attached to the page and decrements
 * the refcount on the page.
 *
 * Return: Data that was attached to the page.
 */
static inline void *detach_page_private(struct page *page)
{
	void *data = (void *)page_private(page);

	if (!PagePrivate(page))
		return NULL;
	ClearPagePrivate(page);
	set_page_private(page, 0);
	put_page(page);

	return data;
}
'''
    text = text.replace(anchor, anchor + helpers, 1)
    mm.write_text(text)
    print("edited include/linux/mm.h: attach/detach_page_private")
else:
    print("already applied include/linux/mm.h: attach/detach")

frag = SRC / "tools/tbj606f/configs/lenovopatch-p11.config"
body = frag.read_text()
lines = [l for l in body.splitlines() if l.strip() != "CONFIG_DYNAMIC_DEBUG=y"]
if "# CONFIG_DYNAMIC_DEBUG is not set" not in lines:
    lines.append("# CONFIG_DYNAMIC_DEBUG is not set")
frag.write_text("\n".join(lines) + "\n")
print("edited fragment: dynamic debug off")
