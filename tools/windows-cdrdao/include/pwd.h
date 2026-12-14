/* Windows stand-in: cdrdao only reads the user name for CDDB. */
#ifndef CDG_PWD_H
#define CDG_PWD_H
struct passwd { char *pw_name; char *pw_dir; };
static inline struct passwd *getpwuid(int) { return 0; }
#endif
