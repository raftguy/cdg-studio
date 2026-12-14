/* Minimal iconv stand-in for the Windows build: CD-TEXT is not used by
   CD+G Studio's burner, so conversions just copy bytes through. */
#ifndef STUB_ICONV_H
#define STUB_ICONV_H
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef void *iconv_t;
iconv_t iconv_open(const char *to, const char *from);
size_t iconv(iconv_t cd, char **in, size_t *inleft, char **out, size_t *outleft);
int iconv_close(iconv_t cd);
#ifdef __cplusplus
}
#endif
#endif
