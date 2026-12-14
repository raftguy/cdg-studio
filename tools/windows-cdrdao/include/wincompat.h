/* Force-included in the MinGW build of cdrdao for CD+G Studio. Supplies the
   few POSIX bits cdrdao touches that Windows lacks; none of them matter for
   burning (signals only cover Ctrl+C clean-up, uid checks are for setuid). */
#ifndef CDG_WINCOMPAT_H
#define CDG_WINCOMPAT_H
#ifdef _WIN32
#include <signal.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
#ifndef SIGALRM
#define SIGALRM 14
#endif
#ifndef SIGPIPE
#define SIGPIPE 13
#endif
#ifndef SIGHUP
#define SIGHUP 1
#endif
#ifndef SIGQUIT
#define SIGQUIT 3
#endif
#ifndef SIGCHLD
#define SIGCHLD 17
#endif
typedef unsigned long cdg_sigset_t;
#define sigset_t cdg_sigset_t
struct sigaction { void (*sa_handler)(int); sigset_t sa_mask; int sa_flags; };
#ifndef SA_RESTART
#define SA_RESTART 0
#endif
#ifndef SIG_BLOCK
#define SIG_BLOCK 0
#define SIG_UNBLOCK 1
#define SIG_SETMASK 2
#endif
static inline int sigemptyset(sigset_t *s) { *s = 0; return 0; }
static inline int sigaddset(sigset_t *s, int n) { *s |= 1UL << n; return 0; }
static inline int sigprocmask(int, const sigset_t *, sigset_t *) { return 0; }
static inline int sigaction(int sig, const struct sigaction *a, struct sigaction *o) {
  void (*prev)(int) = SIG_DFL;
  if (a && (sig == SIGINT || sig == SIGTERM || sig == SIGABRT)) prev = signal(sig, a->sa_handler);
  if (o) { o->sa_handler = prev; o->sa_mask = 0; o->sa_flags = 0; }
  return 0;
}
static inline unsigned alarm(unsigned) { return 0; }
static inline int geteuid(void) { return 1; }
static inline int getuid(void) { return 1; }
static inline int getegid(void) { return 1; }
static inline int getgid(void) { return 1; }
static inline int setuid(int) { return 0; }
static inline int setgid(int) { return 0; }
static inline int seteuid(int) { return 0; }
static inline int setegid(int) { return 0; }
#ifndef F_GETFL
#define F_GETFL 3
#define F_SETFL 4
#endif
#ifndef O_NONBLOCK
#define O_NONBLOCK 0x4000
#endif
static inline int fcntl(int, int, ...) { return 0; }
#ifdef __cplusplus
}
#endif
/* Open every file in binary mode, as Cygwin does. Text mode stops reading a track file
   at the first 0x1A byte. */
#include <fcntl.h>
#include <stdlib.h>
__attribute__((constructor)) static void cdg_binary_files(void) { _fmode = _O_BINARY; }
#endif
#endif
#ifdef _WIN32
#ifndef CDG_WINCOMPAT_PROC
#define CDG_WINCOMPAT_PROC
#include <errno.h>
/* "copy --on-the-fly" needs fork(); it simply reports failure on Windows. */
#ifndef SIGKILL
#define SIGKILL 9
#endif
static inline int pipe(int *) { errno = ENOSYS; return -1; }
static inline int fork(void) { errno = ENOSYS; return -1; }
static inline int setsid(void) { return -1; }
static inline int kill(int, int) { return -1; }
static inline int wait(int *) { return -1; }
#endif
#endif
