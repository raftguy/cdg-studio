// Windows build of cdrdao for CD+G Studio: CDDB lookups are not needed for
// burning, so this stands in for Cddb.cc and reports them as unavailable.
#include <config.h>
#include "Toc.h"
#include "log.h"
#include "Cddb.h"

Cddb::Cddb(Toc *t) : toc_(t), serverList_(0), selectedServer_(0), fd_(-1),
  connected_(0), timeout_(60), httpMode_(0), httpCmd_(0), httpData_(0),
  queryResults_(0), cddbEntry_(0) {}
Cddb::~Cddb() {}
void Cddb::localCddbDirectory(const std::string &d) { localCddbDirectory_ = d; }
void Cddb::appendServer(const char *) {}
void Cddb::timeout(int t) { timeout_ = t; }
int Cddb::connectDb(const char *, const char *, const char *, const char *) {
  log_message(-2, "CDDB is not available in this Windows build.");
  return 1;
}
int Cddb::queryDb(QueryResults **) { return 1; }
int Cddb::readDb(const char *, const char *, CddbEntry **) { return 1; }
int Cddb::addAsCdText(Toc *) { return 1; }
void Cddb::printDbQuery() {}
bool Cddb::printDbEntry() { return false; }
