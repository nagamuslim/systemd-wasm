/* Userspace mmap emulation for wasm Linux (no kernel mmap): use as  -include mmap_shim.h  and link mmap_shim.o
 * Supported: MAP_ANONYMOUS (private or "shared": NOT shared with other processes), file maps (copied in with pread;
 * MAP_SHARED+PROT_WRITE is written back on msync/munmap, so it is NOT coherent between processes meanwhile).
 * Not supported: MAP_FIXED over foreign memory, partial munmap, real sharing, fbdev/device maps. */
#ifndef MMAP_SHIM_H
#define MMAP_SHIM_H
#include <stddef.h>
#include <sys/types.h>
#ifndef PROT_READ
#define PROT_NONE 0
#define PROT_READ 1
#define PROT_WRITE 2
#define PROT_EXEC 4
#endif
#ifndef MAP_SHARED
#define MAP_SHARED 1
#define MAP_PRIVATE 2
#define MAP_FIXED 0x10
#define MAP_ANONYMOUS 0x20
#endif
#ifndef MAP_FAILED
#define MAP_FAILED ((void *)-1)
#endif
#ifndef MS_SYNC
#define MS_ASYNC 1
#define MS_INVALIDATE 2
#define MS_SYNC 4
#endif
#ifndef MREMAP_MAYMOVE
#define MREMAP_MAYMOVE 1
#endif
void *mmap(void *, size_t, int, int, int, off_t);
int munmap(void *, size_t);
int msync(void *, size_t, int);
int mprotect(void *, size_t, int);
int madvise(void *, size_t, int);
void *mremap(void *, size_t, size_t, int, ...);
#endif
