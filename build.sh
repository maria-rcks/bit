#!/bin/bash
# Build the static Linux binary: Blood emits LLVM IR, clang and lld link it against musl.
# usage: ./build.sh [OUT] [https]
#   OUT is dist/git unless given. `https` also makes `git-bit-https` beside it, the program that connects to servers for
#   `clone`, `fetch`, `pull`, `push` and `ls-remote` over HTTP. It has AWS-LC inside, and the first such build fetches and
#   compiles that, which takes a minute, a C++ compiler's headers, cmake and ninja. TLS_DIR names a folder that has it already.
# Needs Blood 0.0.30, clang, lld and musl-dev. MUSL and MUSL_INCLUDE name another C library. BIT_REVISION is what
# `git --version` shows; without it that is the commit.
set -euo pipefail
https=; args=(); for x in "$@"; do case $x in https) https=1 ;; all) ;; *) args+=("$x") ;; esac; done
top=$(cd "$(dirname "$0")" && pwd); out=$(realpath -m "${args[0]:-$top/dist/git}"); mkdir -p "$(dirname "$out")"; w=$(mktemp -d); trap 'rm -rf "$w"' EXIT
rev=${BIT_REVISION:-$(git -C "$top" rev-parse --short=7 HEAD 2> /dev/null || echo unknown)}
[[ $rev =~ ^[A-Za-z0-9._+-]+$ ]] || { echo "build.sh: an odd BIT_REVISION" >&2; exit 1; }
# A command that is only in one of the two lists would go to the original without a word.
f=$top/lib/front.blood; [ "$(grep -E '^ *"[a-z-]+"( \| "[a-z-]+")* => (bit|transport)\.' "$f" | sed 's/ => .*//' | grep -oE '[a-z][a-z-]*' | sort)" = "$(sed -n 's/^priv const COMMANDS: .* = //p' "$f" | grep -oE '"[a-z-]+"' | tr -d '"' | sort)" ] || { echo "build.sh: COMMANDS and pick() in lib/front.blood differ" >&2; exit 1; }
mkdir "$w/git" "$w/o"; cp -r "$top"/{lib,read,transport,write,main.blood,package.blood,package.lock} "$w/git/"
sed -i "s/^priv const REVISION: str = \"dev\"$/priv const REVISION: str = \"$rev\"/" "$w/git/main.blood"; grep -q "REVISION: str = \"$rev\"" "$w/git/main.blood"
(cd "$w/git" && blood pkg fetch > /dev/null && blood build bit.main --emit ir -o "$w/ir")
cflags=$(sed -n 's/^cflags: //p' "$w/ir/MANIFEST.txt" | sed 's/-fPIC/-fno-pic/')
# The runtime's crash reporter costs seven system calls per start; the default signal action stays.
sed -i '/^@llvm.global_ctors = /d' "$w"/ir/*.ll
# A function with a loop starts a cache line. Blood did this itself up to 0.0.28, and without it `grep` takes a few per cent longer.
align() {
  awk 'function out(  i) { if (loop && n[1] !~ / align 64| cold[ {]/) { i = match(n[1], / (personality |![a-z]|\{$)/); n[1] = substr(n[1], 1, i - 1) " align 64" substr(n[1], i) }
      for (i = 1; i <= k; i++) print n[i]; k = loop = 0; split("", seen) }
    /^define / { inside = 1 } !inside { print; next } { n[++k] = $0 } /^}/ { inside = 0; out(); next }
    /^[^ ]+:/ { seen[substr($1, 1, index($1, ":") - 1)] = 1 }
    !loop && / label %/ { s = $0; while (match(s, /label %[^, \]]+/)) { if (substr(s, RSTART + 7, RLENGTH - 7) in seen) { loop = 1; break }; s = substr(s, RSTART + RLENGTH) } }' "$1" > "$1.a"
  [ "$(wc -l < "$1")" = "$(wc -l < "$1.a")" ] && mv "$1.a" "$1"
}
for f in "$w"/ir/*.ll; do align "$f"; done
# Blood's own block cache stays. It costs 0.1 ms per start, but without it
# every thread waits for musl's one allocator lock: `add -A` on 20,000 files takes four times as long.
ls "$w"/ir/*.ll | xargs -P "$(nproc)" -I{} sh -c 'clang -c '"$cflags"' -flto=full "$1" -o "$2/$(basename "$1").o"' _ {} "$w/o"
# The mark by which our tools know each other, under any path and as a copy: none starts a file that has it as
# "the original". A note is loaded with the program, so the linker puts it first in the file and strip keeps it.
printf '%s\n' '__attribute__((used, section(".note.blood-tool"), aligned(4))) static const struct { int name, text, kind; char owner[12], tool[4]; } mark = {11, 4, 1, "blood-tool", "git"};' > "$w/mark.c"
clang -c "$w/mark.c" -o "$w/o/mark.o"
m=${MUSL:-/usr/lib/x86_64-linux-musl}
clang -O2 -march=x86-64-v3 -flto=full -fuse-ld=lld -static -nostdlib -Wl,--gc-sections -Wl,-O2 -Wl,-s -Wl,--build-id=none \
  -Wl,-z,norelro -Wl,-z,noseparate-code "$m/crt1.o" "$m/crti.o" "$w"/o/*.o "$m/libc.a" "$(clang --print-libgcc-file-name)" "$m/crtn.o" -o "$out"
head -c 1024 "$out" | grep -aq blood-tool || { echo "build.sh: the mark isn't at the start of the file" >&2; exit 1; }

# The program that connects. It stays apart from `git` because the library would make each start of `git` a third slower.
[ -n "$https" ] || exit 0
to=$(dirname "$out")/git-bit-https
# burl's files, unchanged since the commit that https/burl.sha256 names.
(cd "$top/https" && grep -v '^#' burl.sha256 | sha256sum -c --quiet)
# Not in this folder: it holds links, and `blood` reads no package with links in it. Its name goes with its source.
tls=${TLS_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/bit/tls-$(cat "$top/tls/build.sh" "$top/tls/tls.c" | sha256sum | cut -c1-12)}; "$top/tls/build.sh" "$tls" & making=$!
mkdir "$w/h" "$w/p"; cp -r "$top/https" "$w/https"; (cd "$w/https" && blood pkg fetch > /dev/null && blood build burl.main --emit ir -o "$w/hir" > /dev/null)
sed -i '/^@llvm.global_ctors = /d' "$w"/hir/*.ll; for f in "$w"/hir/*.ll; do align "$f"; done; cflags=$(sed -n 's/^cflags: //p' "$w/hir/MANIFEST.txt")
ls "$w"/hir/*.ll | xargs -P "$(nproc)" -I{} sh -c 'clang -c '"$cflags"' -flto=full "$1" -o "$2/$(basename "$1").o"' _ {} "$w/h"
sed 's/"git"}/"net"}/' "$w/mark.c" > "$w/p/mark.c"; clang -c -fPIC "$w/p/mark.c" -o "$w/h/mark.o"; wait $making
# It lies at other addresses each time, and its tables are read-only once it runs.
clang -O2 -march=x86-64-v3 -flto=full -fuse-ld=lld -static-pie -nostdlib -Wl,--gc-sections -Wl,-O2 -Wl,-s -Wl,--build-id=none -Wl,-z,relro -Wl,-z,now -Wl,--pack-dyn-relocs=relr \
  "$m/rcrt1.o" "$m/crti.o" "$w"/h/*.o "$tls/tls.a" "$m/libc.a" "$(clang --print-libgcc-file-name)" "$m/crtn.o" -o "$to"
head -c 1024 "$to" | grep -aq blood-tool || { echo "build.sh: the mark isn't at the start of git-bit-https" >&2; exit 1; }
