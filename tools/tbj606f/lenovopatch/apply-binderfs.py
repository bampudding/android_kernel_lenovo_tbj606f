"""Port android-4.19 binderfs into the P11 CAF binder driver (minimal hunks)."""
from pathlib import Path
import shutil

ROOT = Path("/root/Develop/GSI-J606F")
SRC = ROOT / "kernel/linux_kernel_lenovo_tbj606f"
FETCH = ROOT / "kernel/android-common-4.19"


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


def create(rel, content, label):
    p = SRC / rel
    if p.exists():
        want = content if isinstance(content, bytes) else content.encode()
        if p.read_bytes() == want:
            print(f"already created {rel}: {label}")
            return
        raise SystemExit(f"{label}: {rel} already exists with different content")
    p.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, bytes):
        p.write_bytes(content)
    else:
        p.write_text(content)
    print(f"created {rel}: {label}")


# --- new files -------------------------------------------------------------
create("drivers/android/binderfs.c", (FETCH / "drivers/android/binderfs.c").read_bytes(), "binderfs.c")
create("include/uapi/linux/android/binderfs.h",
       (FETCH / "include/uapi/linux/android/binderfs.h").read_bytes(), "uapi binderfs.h")
create("drivers/android/binder_internal.h", """/* SPDX-License-Identifier: GPL-2.0 */

#ifndef _LINUX_BINDER_INTERNAL_H
#define _LINUX_BINDER_INTERNAL_H

#include <linux/export.h>
#include <linux/fs.h>
#include <linux/ipc_namespace.h>
#include <linux/list.h>
#include <linux/miscdevice.h>
#include <linux/mutex.h>
#include <linux/refcount.h>
#include <linux/stddef.h>
#include <linux/types.h>
#include <linux/uidgid.h>

struct binder_context {
	struct binder_node *binder_context_mgr_node;
	struct mutex context_mgr_node_lock;
	kuid_t binder_context_mgr_uid;
	const char *name;
};

/**
 * struct binder_device - information about a binder device node
 * @hlist:          list of binder devices (only used for devices requested via
 *                  CONFIG_ANDROID_BINDER_DEVICES)
 * @miscdev:        information about a binder character device node
 * @context:        binder context information
 * @binderfs_inode: inode of the binderfs device node, if any
 * @ref:            refcount for this device
 */
struct binder_device {
	struct hlist_node hlist;
	struct miscdevice miscdev;
	struct binder_context context;
	struct inode *binderfs_inode;
	refcount_t ref;
};

/**
 * binderfs_mount_opts - mount options for binderfs
 * @max: maximum number of allocatable binderfs binder devices
 * @stats_mode: enable binder stats in binderfs.
 */
struct binderfs_mount_opts {
	int max;
	int stats_mode;
};

/**
 * binderfs_info - information about a binderfs mount
 * @ipc_ns:         The ipc namespace the binderfs mount belongs to.
 * @control_dentry: This records the dentry of this binderfs mount
 *                  binder-control device.
 * @root_uid:       uid that needs to be used when a new binder device is
 *                  created.
 * @root_gid:       gid that needs to be used when a new binder device is
 *                  created.
 * @mount_opts:     The mount options in use.
 * @device_count:   The current number of allocated binder devices.
 * @proc_log_dir:   Pointer to the directory dentry containing process-specific
 *                  logs.
 */
struct binderfs_info {
	struct ipc_namespace *ipc_ns;
	struct dentry *control_dentry;
	kuid_t root_uid;
	kgid_t root_gid;
	struct binderfs_mount_opts mount_opts;
	int device_count;
	struct dentry *proc_log_dir;
};

extern const struct file_operations binder_fops;
extern const struct file_operations binder_proc_fops;
extern const struct file_operations binder_state_fops;
extern const struct file_operations binder_stats_fops;
extern const struct file_operations binder_transactions_fops;
extern const struct file_operations binder_transaction_log_fops;

extern char *binder_devices_param;

#ifdef CONFIG_ANDROID_BINDERFS
extern bool is_binderfs_device(const struct inode *inode);
extern struct dentry *binderfs_create_file(struct dentry *dir, const char *name,
					   const struct file_operations *fops,
					   void *data);
extern void binderfs_remove_file(struct dentry *dentry);
extern int __init init_binderfs(void);
#else
static inline bool is_binderfs_device(const struct inode *inode)
{
	return false;
}
static inline struct dentry *binderfs_create_file(struct dentry *dir,
					   const char *name,
					   const struct file_operations *fops,
					   void *data)
{
	return NULL;
}
static inline void binderfs_remove_file(struct dentry *dentry) {}
static inline int __init init_binderfs(void)
{
	return 0;
}
#endif

#endif /* _LINUX_BINDER_INTERNAL_H */
""", "binder_internal.h")

# --- Kconfig / Makefile -----------------------------------------------------
edit("drivers/android/Kconfig",
     "config ANDROID_BINDER_DEVICES\n",
     """config ANDROID_BINDERFS
	bool "Android Binderfs filesystem"
	depends on ANDROID_BINDER_IPC
	default n
	---help---
	  Binderfs is a pseudo-filesystem for the Android Binder IPC driver
	  which can be mounted per-ipc namespace allowing to run multiple
	  instances of Android.
	  Each binderfs mount initially only contains a binder-control device.
	  It can be used to dynamically allocate new binder IPC devices via
	  ioctls.

config ANDROID_BINDER_DEVICES
""", "Kconfig binderfs")
edit("drivers/android/Makefile",
     "obj-$(CONFIG_ANDROID_BINDER_IPC)\t+= binder.o binder_alloc.o\n",
     "obj-$(CONFIG_ANDROID_BINDERFS)\t+= binderfs.o\nobj-$(CONFIG_ANDROID_BINDER_IPC)\t+= binder.o binder_alloc.o\n",
     "Makefile binderfs")

# --- binder.c ---------------------------------------------------------------
edit("drivers/android/binder.c",
     "#include <uapi/linux/android/binder.h>\n",
     "#include <uapi/linux/android/binder.h>\n#include <uapi/linux/android/binderfs.h>\n",
     "binderfs uapi include")
edit("drivers/android/binder.c",
     "static const struct file_operations binder_##name##_fops = { \\\n",
     "const struct file_operations binder_##name##_fops = { \\\n",
     "export debug fops")
edit("drivers/android/binder.c",
     "static char *binder_devices_param = CONFIG_ANDROID_BINDER_DEVICES;\n",
     "char *binder_devices_param = CONFIG_ANDROID_BINDER_DEVICES;\n",
     "export binder_devices_param")
edit("drivers/android/binder.c",
     """struct binder_context {
	struct binder_node *binder_context_mgr_node;
	struct mutex context_mgr_node_lock;

	kuid_t binder_context_mgr_uid;
	const char *name;
};

struct binder_device {
	struct hlist_node hlist;
	struct miscdevice miscdev;
	struct binder_context context;
};
""",
     '#include "binder_internal.h"\n',
     "shared binder structs")
edit("drivers/android/binder.c",
     "\tstruct dentry *debugfs_entry;\n\tstruct binder_alloc alloc;\n",
     "\tstruct dentry *debugfs_entry;\n\tstruct dentry *binderfs_entry;\n\tstruct binder_alloc alloc;\n",
     "binder_proc binderfs_entry")
edit("drivers/android/binder.c",
     "static const struct file_operations binder_fops = {\n",
     "const struct file_operations binder_fops = {\n",
     "export binder_fops")
edit("drivers/android/binder.c",
     "\tbinder_device->context.name = name;\n\tmutex_init(&binder_device->context.context_mgr_node_lock);\n",
     "\tbinder_device->context.name = name;\n\tmutex_init(&binder_device->context.context_mgr_node_lock);\n\trefcount_set(&binder_device->ref, 1);\n",
     "legacy device refcount")

# binder_open: declarations + device selection
edit("drivers/android/binder.c",
     """static int binder_open(struct inode *nodp, struct file *filp)
{
	struct binder_proc *proc;
	struct binder_device *binder_dev;
""",
     """static int binder_open(struct inode *nodp, struct file *filp)
{
	struct binder_proc *proc;
	struct binder_device *binder_dev;
	struct binderfs_info *info;
	struct dentry *binder_binderfs_dir_entry_proc = NULL;
""", "binder_open decls")
edit("drivers/android/binder.c",
     "\tbinder_dev = container_of(filp->private_data, struct binder_device,\n\t\t\t\t  miscdev);\n\tproc->context = &binder_dev->context;\n",
     """\t/* binderfs stashes devices in i_private */
\tif (is_binderfs_device(nodp)) {
\t\tbinder_dev = nodp->i_private;
\t\tinfo = nodp->i_sb->s_fs_info;
\t\tbinder_binderfs_dir_entry_proc = info->proc_log_dir;
\t} else {
\t\tbinder_dev = container_of(filp->private_data,
\t\t\t\t\t  struct binder_device, miscdev);
\t}
\trefcount_inc(&binder_dev->ref);
\tproc->context = &binder_dev->context;
""", "binder_open device selection")

# binder_open: binderfs proc log file after the debugfs block.
p = SRC / "drivers/android/binder.c"
text = p.read_text()
anchor = "\n\treturn 0;\n}\n\nstatic int binder_flush"
if text.count(anchor) != 1:
    raise SystemExit(f"binder_open tail anchor: found {text.count(anchor)}")
binderfs_block = """
	if (binder_binderfs_dir_entry_proc) {
		char strbuf[11];
		struct dentry *binderfs_entry;

		snprintf(strbuf, sizeof(strbuf), "%u", proc->pid);
		/*
		 * Similar to debugfs, the process specific log file is shared
		 * between contexts. If the file has already been created for a
		 * process, the following binderfs_create_file() call will
		 * fail with error code EEXIST if another context of the same
		 * process invoked binder_open(). This is ok since same as
		 * debugfs, the log file will contain information on all
		 * contexts of a given PID.
		 */
		binderfs_entry = binderfs_create_file(binder_binderfs_dir_entry_proc,
			strbuf, &binder_proc_fops, (void *)(unsigned long)proc->pid);
		if (!IS_ERR(binderfs_entry)) {
			proc->binderfs_entry = binderfs_entry;
		} else {
			int error;

			error = PTR_ERR(binderfs_entry);
			if (error != -EEXIST) {
				pr_warn("Unable to create file %s in binderfs (error %d)\\n",
					strbuf, error);
			}
		}
	}
"""
if "binderfs_create_file(binder_binderfs_dir_entry_proc" in text:
    print("already applied drivers/android/binder.c: binder_open binderfs log")
else:
    text = text.replace(anchor, binderfs_block + anchor, 1)
    p.write_text(text)
print("edited drivers/android/binder.c: binder_open binderfs log")

edit("drivers/android/binder.c",
     "\tdebugfs_remove(proc->debugfs_entry);\n\tbinder_defer_work(proc, BINDER_DEFERRED_RELEASE);\n",
     """\tdebugfs_remove(proc->debugfs_entry);

\tif (proc->binderfs_entry) {
\t\tbinderfs_remove_file(proc->binderfs_entry);
\t\tproc->binderfs_entry = NULL;
\t}
\tbinder_defer_work(proc, BINDER_DEFERRED_RELEASE);
""", "binder_release binderfs entry")

# binder_init: declarations + conditional legacy registration + init_binderfs()
edit("drivers/android/binder.c",
     "\tchar *device_name, *device_names, *device_tmp;\n",
     "\tchar *device_name, *device_tmp;\n\tchar *device_names = NULL;\n",
     "binder_init device_names init")
edit("drivers/android/binder.c",
     """\t/*
\t * Copy the module_parameter string, because we don't want to
\t * tokenize it in-place.
\t */
\tdevice_names = kzalloc(strlen(binder_devices_param) + 1, GFP_KERNEL);
\tif (!device_names) {
\t\tret = -ENOMEM;
\t\tgoto err_alloc_device_names_failed;
\t}
\tstrcpy(device_names, binder_devices_param);

\tdevice_tmp = device_names;
\twhile ((device_name = strsep(&device_tmp, ","))) {
\t\tret = init_binder_device(device_name);
\t\tif (ret)
\t\t\tgoto err_init_binder_device_failed;
\t}

\treturn ret;
""",
     """\tif (!IS_ENABLED(CONFIG_ANDROID_BINDERFS) &&
\t    strcmp(binder_devices_param, "") != 0) {
\t\t/*
\t\t * Copy the module_parameter string, because we don't want to
\t\t * tokenize it in-place.
\t\t */
\t\tdevice_names = kstrdup(binder_devices_param, GFP_KERNEL);
\t\tif (!device_names) {
\t\t\tret = -ENOMEM;
\t\t\tgoto err_alloc_device_names_failed;
\t\t}

\t\tdevice_tmp = device_names;
\t\twhile ((device_name = strsep(&device_tmp, ","))) {
\t\t\tret = init_binder_device(device_name);
\t\t\tif (ret)
\t\t\t\tgoto err_init_binder_device_failed;
\t\t}
\t}

\tret = init_binderfs();
\tif (ret)
\t\tgoto err_init_binder_device_failed;

\treturn ret;
""", "binder_init binderfs")

frag = SRC / "tools/tbj606f/configs/lenovopatch-p11.config"
body = frag.read_text()
if "CONFIG_ANDROID_BINDERFS=y" not in body:
    frag.write_text(body.rstrip("\n") + "\nCONFIG_ANDROID_BINDERFS=y\n")
    print("edited tools/tbj606f/configs/lenovopatch-p11.config: binderfs on")
print("binderfs port applied")
