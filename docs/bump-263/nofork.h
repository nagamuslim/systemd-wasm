#include <errno.h>
static inline int fork(void){errno=ENOSYS;return -1;}
