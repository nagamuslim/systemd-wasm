/* libucontext stand-in for wasm32. wasm cannot switch native stacks, so these fail with ENOSYS.
 * systemd v262 links its sd-future "fiber" code against libucontext on musl; the stripped PID1/systemctl
 * port never starts a fiber, so the symbols only have to exist. Anything that DOES create a fiber fails cleanly. */
#include <ucontext.h>
#include <errno.h>
int getcontext(ucontext_t *c) { (void)c; errno = ENOSYS; return -1; }
int setcontext(const ucontext_t *c) { (void)c; errno = ENOSYS; return -1; }
int swapcontext(ucontext_t *o, const ucontext_t *n) { (void)o; (void)n; errno = ENOSYS; return -1; }
void makecontext(ucontext_t *c, void (*f)(void), int argc, ...) { (void)c; (void)f; (void)argc; }
