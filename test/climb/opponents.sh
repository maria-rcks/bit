#!/bin/bash
# opponents.sh: puts the rivals of climb.py in ~/climb/opp, each at its newest version, built or packaged as its authors do.
# Needs a C compiler, cmake, bison, and the headers of zlib, OpenSSL, curl, expat, PCRE2, libbsd, libuuid, libmd, libtls (LibreTLS) and ncurses.
set -eu
mkdir -p ~/climb/opp ~/climb/log; cd ~/climb/opp; X=x86_64-unknown-linux
get() { [ -e "$2" ] || curl -fsSL "$1" -o "$2"; }
if [ ! -x git298/bin/git ]; then
  get https://mirrors.edge.kernel.org/pub/software/scm/git/git-2.98.0.tar.xz git-2.98.0.tar.xz; curl -fsSL https://mirrors.edge.kernel.org/pub/software/scm/git/sha256sums.asc | grep ' git-2.98.0.tar.xz$' | sha256sum -c -
  mkdir -p src; tar xJf git-2.98.0.tar.xz -C src; O="prefix=$PWD/git298 NO_TCLTK=1 USE_LIBPCRE2=1"; (cd src/git-2.98.0; make -j"$(nproc)" $O CFLAGS="-O3 -march=x86-64-v3" all; make $O CFLAGS="-O3 -march=x86-64-v3" install) > ~/climb/log/git298 2>&1
fi
[ -x gix/gix ] || { get https://github.com/GitoxideLabs/gitoxide/releases/download/v0.62.0/gitoxide-max-pure-v0.62.0-$X-gnu.tar.gz gix.tgz; mkdir -p gix; tar xzf gix.tgz -C gix --strip-components=1; }
[ -x lg2/build/examples/lg2 ] || { get https://github.com/libgit2/libgit2/archive/refs/tags/v2.0.0.tar.gz lg2.tgz; mkdir -p lg2; tar xzf lg2.tgz -C lg2 --strip-components=1
  (cmake -S lg2 -B lg2/build -DCMAKE_BUILD_TYPE=Release -DBUILD_EXAMPLES=ON -DBUILD_TESTS=OFF -DBUILD_SHARED_LIBS=OFF -DCMAKE_C_FLAGS="-O3 -march=x86-64-v3"; cmake --build lg2/build -j"$(nproc)") > ~/climb/log/lg2 2>&1; }
[ -x jj/jj ] || { get https://github.com/jj-vcs/jj/releases/download/v0.48.0/jj-v0.48.0-$X-musl.tar.gz jj.tgz; mkdir -p jj; tar xzf jj.tgz -C jj; }
[ -x sl/sl ] || { get "https://github.com/facebook/sapling/releases/download/0.2.20261103-145137%2B6282ac56/sapling-0.2.20261103-145137%2B6282ac56-linux-x64.tar.xz" sl.txz; mkdir -p sl; tar xJf sl.txz -C sl; }
[ -x got/bin/got ] || { get https://gameoftrees.org/releases/portable/got-portable-0.133.tar.gz got.tgz; mkdir -p src; tar xzf got.tgz -C src
  (cd src/got-portable-0.133; ./configure --prefix="$HOME/climb/opp/got" CFLAGS="-O3 -march=x86-64-v3"; make -j"$(nproc)"; make install) > ~/climb/log/got 2>&1; }
for t in git298/bin/git gix/gix jj/jj sl/sl got/bin/got; do printf '%-18s' "$t"; "./$t" --version 2>&1 | head -1; done
