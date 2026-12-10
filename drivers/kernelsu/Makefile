# SPDX-License-Identifier: GPL-2.0
# Vendored KernelSU-Next v1.1.1 (0d6bdc6364cbfc73517dcfdf7ab23b0ba8045553).
# No Git, network access, or source-tree edits are performed by Kbuild.
obj-$(CONFIG_KSU) += kernelsu.o
kernelsu-y := ksu.o allowlist.o apk_sign.o sucompat.o throne_tracker.o core_hook.o
kernelsu-y += ksud.o kernel_compat.o selinux/selinux.o selinux/sepolicy.o selinux/rules.o

ccflags-y += -I$(srctree)/security/selinux -I$(srctree)/security/selinux/include
ccflags-y += -I$(objtree)/security/selinux -include $(srctree)/include/uapi/asm-generic/errno.h
ccflags-y += -DKSU_VERSION=12851 -DKSU_MANAGER_PACKAGE=\"com.rifsxd.ksunext\"
ccflags-y += -DEXPECTED_MANAGER_SIZE=0x3e6
ccflags-y += -DEXPECTED_MANAGER_HASH=\"79e590113c4c4c0c222978e413a5faa801666957b1212a328e46c00c69821bf7\"

ifneq ($(shell grep -q ' current_sid(void)' $(srctree)/security/selinux/include/objsec.h && echo y),)
ccflags-y += -DKSU_COMPAT_HAS_CURRENT_SID
endif
ifneq ($(shell grep -q 'struct selinux_state ' $(srctree)/security/selinux/include/security.h && echo y),)
ccflags-y += -DKSU_COMPAT_HAS_SELINUX_STATE
endif
ifneq ($(shell grep -q 'strncpy_from_user_nofault' $(srctree)/include/linux/uaccess.h && echo y),)
ccflags-y += -DKSU_STRNCPY_FROM_USER_NOFAULT
endif
ifneq ($(shell grep -q 'ssize_t kernel_read' $(srctree)/fs/read_write.c && echo y),)
ccflags-y += -DKSU_KERNEL_READ
endif
ifneq ($(shell grep 'ssize_t kernel_write' $(srctree)/fs/read_write.c | grep -q 'const void' && echo y),)
ccflags-y += -DKSU_KERNEL_WRITE
endif
ifneq ($(shell grep -q 'atomic_t filter_count;' $(srctree)/include/linux/seccomp.h && echo y),)
ccflags-y += -DKSU_HAS_SECCOMP_FILTER_COUNT
endif

ccflags-y += -Wno-implicit-function-declaration -Wno-strict-prototypes -Wno-int-conversion
ccflags-y += -Wno-gcc-compat -Wno-declaration-after-statement -Wno-unused-function
