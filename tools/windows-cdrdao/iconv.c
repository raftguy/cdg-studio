#include <string.h>
#include <errno.h>
#include "iconv.h"
iconv_t iconv_open(const char *to, const char *from) { (void)to; (void)from; return (iconv_t)1; }
size_t iconv(iconv_t cd, char **in, size_t *inleft, char **out, size_t *outleft) {
  (void)cd;
  if (!in || !*in) return 0;
  size_t n = *inleft < *outleft ? *inleft : *outleft;
  memcpy(*out, *in, n); *in += n; *out += n; *inleft -= n; *outleft -= n;
  if (*inleft) { errno = E2BIG; return (size_t)-1; }
  return 0;
}
int iconv_close(iconv_t cd) { (void)cd; return 0; }
