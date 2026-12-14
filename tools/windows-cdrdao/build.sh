#!/bin/bash
# Builds cdrdao.exe for Windows (64-bit, no extra DLLs) from the official cdrdao source,
# for the Windows burn helper in "Burn CD+G/windows". Runs on Ubuntu/Debian with MinGW:
#
#   sudo apt-get install -y g++-mingw-w64-x86-64-posix build-essential curl
#   tools/windows-cdrdao/build.sh [OUTPUT.exe]
#
# cdrdao already has a native Windows drive interface (ScsiIf-nt.cc); upstream only builds
# it under Cygwin. This script cross-compiles it with MinGW instead, using the small
# stand-ins in this folder for Unix-only pieces that burning doesn't use (CDDB lookups,
# fork-based "copy --on-the-fly", setuid checks, CD-TEXT character conversion), and it
# links MinGW's binmode.o so files are read as binary.
# The burning code itself is unchanged.
set -euo pipefail

VERSION=1.2.6
SHA256=0cf29e1183ffd8e4d167c403d7a6ea2109a2dd4cd97e61f80417cf1373220ff4
URL="https://sourceforge.net/projects/cdrdao/files/rel_${VERSION//./_}/cdrdao-${VERSION}.tar.bz2/download"
HOST=x86_64-w64-mingw32

HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="$(realpath -m "${1:-$HERE/../../Burn CD+G/windows/cdrdao.exe}")"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
cd "$WORK"

echo "Downloading cdrdao $VERSION"
curl -fsSL -o cdrdao.tar.bz2 "$URL"
echo "$SHA256  cdrdao.tar.bz2" | sha256sum -c -

# The parser generator (pccts) has to run on this machine, so build it natively first.
mkdir native && tar xjf cdrdao.tar.bz2 -C native
(cd native/cdrdao-$VERSION && ./configure --without-gcdmaster >/dev/null && make -C pccts >/dev/null)
PCCTS="$WORK/native/cdrdao-$VERSION/pccts"

# Stand-in iconv (CD-TEXT conversion only; CD+G discs don't use CD-TEXT).
mkdir -p stub/lib
$HOST-gcc -O2 -I"$HERE/include" -c "$HERE/iconv.c" -o stub/iconv.o
$HOST-ar rcs stub/lib/libiconv.a stub/iconv.o

tar xjf cdrdao.tar.bz2
cd cdrdao-$VERSION
cp "$HERE/Cddb-stub.cc" trackdb/Cddb.cc
sed -i '0,/#include/s//#include <stdint.h>\n#include/' trackdb/lec.cc
# Track files must be read as binary. cdrdao already does that for Cygwin; do it for MinGW too.
sed -i 's/^#ifdef __CYGWIN__$/#if defined(__CYGWIN__) || defined(_WIN32)/' trackdb/TrackData.cc

CPPFLAGS="-I$HERE/include" \
LDFLAGS="-L$WORK/stub/lib -static -static-libgcc -static-libstdc++" \
  ./configure --host=$HOST --without-gcdmaster --without-lame --without-ogg-support \
    --without-mp3-support --disable-dependency-tracking --with-libiconv-prefix="$WORK/stub" >/dev/null

make -j"$(nproc)" ANTLR="$PCCTS/antlr/antlr" DLG="$PCCTS/dlg/dlg" -C trackdb >/dev/null
make -j"$(nproc)" -C paranoia >/dev/null
# binmode.o makes every file open in binary mode, as under Cygwin. Without it, MinGW opens
# files as text and reading a track file stops early at the first 0x1A byte.
make -j"$(nproc)" CXXFLAGS="-O2 -include $HERE/include/wincompat.h -fpermissive" -C dao \
  LDFLAGS="-L$WORK/stub/lib -static -static-libgcc -static-libstdc++ $($HOST-gcc -print-file-name=binmode.o)" >/dev/null

$HOST-strip dao/cdrdao.exe
mkdir -p "$(dirname "$OUT")"
cp dao/cdrdao.exe "$OUT"
echo "Built $OUT"
sha256sum "$OUT"
