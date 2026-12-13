/* Force-included (-include) into every systemd translation unit on wasm32.
 * This musl hides mmap, the PROT and MAP constants and fork() on wasm; restore declarations (mmap is emulated by mmap_shim.o,
 * fork() is a stub that fails with ENOSYS because the kernel is no-MMU). */
#ifndef WASM_COMPAT_H
#define WASM_COMPAT_H
#include "mmap_shim.h"
#include <sys/types.h>
#ifndef MFD_CLOEXEC
#include <linux/memfd.h>
#endif
pid_t fork(void);
int memfd_create(const char *, unsigned);
int mlockall(int);
int munlockall(void);
/* newer syscall numbers/constants that this musl's headers lack (values from kernel asm-generic/unistd.h, linux/stat.h) */
#ifndef __NR_fchmodat2
#define __NR_fchmodat2 452
#endif
#ifndef __NR_setxattrat
#define __NR_setxattrat 463
#endif
#ifndef __NR_removexattrat
#define __NR_removexattrat 466
#endif
#ifndef __NR_open_tree_attr
#define __NR_open_tree_attr 467
#endif
#ifndef STATX_SUBVOL
#define STATX_SUBVOL 0x00008000U
#endif
#ifndef STATX_WRITE_ATOMIC
#define STATX_WRITE_ATOMIC 0x00010000U
#endif
#ifndef STATX_ATTR_WRITE_ATOMIC
#define STATX_ATTR_WRITE_ATOMIC 0x00400000
#endif
#ifndef MAP_STACK
#define MAP_STACK 0x020000
#endif
#endif
