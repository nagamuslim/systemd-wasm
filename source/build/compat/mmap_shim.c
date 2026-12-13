#include <fcntl.h>
#include <unistd.h>
#define _GNU_SOURCE
#include "mmap_shim.h"
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
#include <stdarg.h>
struct map { void *p; size_t len; int fd; off_t off; int wb; char *shadow; struct map *next; };
static struct map *maps;
static struct map *find(void *p) { for (struct map *m = maps; m; m = m->next) if (m->p == p) return m; return 0; }
/* Write back only the 4 KiB blocks that differ from the shadow copy taken at map time / last flush. */
static int writeback(struct map *m) {
  if (!m->wb) return 0;
  for (size_t i = 0; i < m->len; i += 4096) {
    size_t n = m->len - i < 4096 ? m->len - i : 4096;
    if (!memcmp((char *)m->p + i, m->shadow + i, n)) continue;
    size_t done = 0;
    while (done < n) { ssize_t k = pwrite(m->fd, (char *)m->p + i + done, n - done, m->off + i + done); if (k <= 0) return -1; done += k; }
    memcpy(m->shadow + i, (char *)m->p + i, n);
  }
  return 0;
}
/* Shared mappings are plain memory here, so "coherence" means flushing at the points where programs signal
 * that file contents changed (journald calls ftruncate() after every append, fsync() on rotate/offline). */
void __mmap_flush_all(void) { for (struct map *m = maps; m; m = m->next) writeback(m); }
int __real_ftruncate(int, off_t); int __real_fsync(int); int __real_fdatasync(int);
int __wrap_ftruncate(int fd, off_t len) { __mmap_flush_all(); return __real_ftruncate(fd, len); }
int __wrap_fsync(int fd) { __mmap_flush_all(); return __real_fsync(fd); }
int __wrap_fdatasync(int fd) { __mmap_flush_all(); return __real_fdatasync(fd); }
void *mmap(void *addr, size_t len, int prot, int flags, int fd, off_t off) {
  (void)addr; (void)prot;
  if (!len || (off & 4095)) { errno = EINVAL; return MAP_FAILED; }
  if (flags & MAP_FIXED) { errno = ENOSYS; return MAP_FAILED; }
  size_t sz = (len + 4095) & ~(size_t)4095;
  void *p = aligned_alloc(4096, sz); if (!p) { errno = ENOMEM; return MAP_FAILED; }
  struct map *m = calloc(1, sizeof *m); if (!m) { free(p); errno = ENOMEM; return MAP_FAILED; }
  if (flags & MAP_ANONYMOUS) memset(p, 0, sz);
  else {
    if (fd < 0) { free(p); free(m); errno = EBADF; return MAP_FAILED; }
    memset(p, 0, sz); size_t got = 0;
    while (got < len) { ssize_t k = pread(fd, (char *)p + got, len - got, off + got); if (k < 0) { free(p); free(m); return MAP_FAILED; } if (!k) break; got += k; }
    if ((flags & MAP_SHARED) && (prot & PROT_WRITE)) { int d = fcntl(fd, F_DUPFD_CLOEXEC, 3); if (d < 0) { free(p); free(m); return MAP_FAILED; } m->wb = 1; m->fd = d; m->off = off; m->shadow = malloc(sz); if (!m->shadow) { close(d); free(p); free(m); errno = ENOMEM; return MAP_FAILED; } memcpy(m->shadow, p, sz); }
  }
  m->p = p; m->len = len; m->next = maps; maps = m; return p;
}
int msync(void *a, size_t l, int f) { (void)l; (void)f; struct map *m = find(a); return m ? writeback(m) : (errno = EINVAL, -1); }
int munmap(void *a, size_t l) {
  (void)l; struct map **pp = &maps;
  for (; *pp; pp = &(*pp)->next) if ((*pp)->p == a) { struct map *m = *pp; int r = writeback(m); if (m->wb) { close(m->fd); free(m->shadow); } *pp = m->next; free(m->p); free(m); return r; }
  errno = EINVAL; return -1;
}
int mprotect(void *a, size_t l, int p) { (void)a; (void)l; (void)p; return 0; }
int madvise(void *a, size_t l, int v) { (void)a; (void)l; (void)v; return 0; }
void *mremap(void *old, size_t olen, size_t nlen, int flags, ...) {
  struct map *m = find(old); if (!m || !(flags & MREMAP_MAYMOVE)) { errno = m ? ENOMEM : EINVAL; return MAP_FAILED; }
  size_t sz = (nlen + 4095) & ~(size_t)4095; void *p = aligned_alloc(4096, sz); if (!p) { errno = ENOMEM; return MAP_FAILED; }
  writeback(m); memset(p, 0, sz); memcpy(p, old, olen < nlen ? olen : nlen); if (m->wb) { char *ns = malloc(sz); if (!ns) { free(p); errno = ENOMEM; return MAP_FAILED; } memset(ns, 0, sz); memcpy(ns, m->shadow, olen < nlen ? olen : nlen); free(m->shadow); m->shadow = ns; } free(m->p); m->p = p; m->len = nlen; return p;
}
