/* Windows stand-in: cdrdao only uses uname() to name the host for CDDB. */
#ifndef CDG_UTSNAME_H
#define CDG_UTSNAME_H
#include <string.h>
struct utsname { char sysname[65], nodename[65], release[65], version[65], machine[65]; };
static inline int uname(struct utsname *u) { memset(u, 0, sizeof *u); strcpy(u->sysname, "Windows"); strcpy(u->nodename, "localhost"); return 0; }
#endif
