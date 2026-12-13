#include <errno.h>
#include <sys/types.h>
/* no-MMU kernel: fork() cannot exist. Callers must use posix_spawn()/vfork+exec. */
pid_t fork(void) { errno = ENOSYS; return -1; }
/* no-MMU: all memory is resident anyway, so "locking" it is trivially satisfied. */
int mlockall(int flags) { (void)flags; return 0; }
int munlockall(void) { return 0; }
