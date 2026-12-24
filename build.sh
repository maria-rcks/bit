#!/bin/bash
# Build the static Linux binary: Blood emits LLVM IR, clang and lld link it against musl.
# usage: ./build.sh [OUT] [checked|read|all]
#   `all` is everything. `read` leaves out all that writes, deletes or sends. `checked`, the default, has the reading
#   commands and those in the line below; the rest is cut from its source before it is compiled.
# OUT is dist/git unless given. Needs Blood 0.0.22, clang, lld and musl-dev.
WITH=${WITH:-gc add read-tree write-tree commit-tree hash-object init update-ref restore worktree commit tag branch apply switch checkout merge stash}
set -eu
here=$(cd "$(dirname "$0")" && pwd); out=$(realpath -m "${1:-$here/dist/git}"); mkdir -p "$(dirname "$out")"; (cd "$here" && blood pkg fetch > /dev/null 2>&1); w=$(mktemp -d); trap 'rm -rf "$w"' EXIT
mode=${2:-checked}; case $mode in checked|read|all) ;; *) echo "build.sh: checked, read or all" >&2; exit 1;; esac
if [ "$mode" = read ]; then
  mkdir "$w/git"; cp -r "$here"/{lib,read,transport,wlib,write,main.blood,package.blood,package.lock,.blood} "$w/git/"; here=$w/git; sed -i 's/^priv const WRITES: bool = true$/priv const WRITES: bool = false/' "$here/main.blood"
  grep -q '^priv const WRITES: bool = false$' "$here/main.blood"
fi
if [ "$mode" = checked ]; then
  mkdir "$w/git"; cp -r "$here"/{lib,read,transport,wlib,write,main.blood,package.blood,package.lock,.blood} "$w/git/"; here=$w/git; m=$here/main.blood f=$here/lib/front.blood; has() { case " $WITH " in *" $1 "*) ;; *) return 1;; esac; }
  # One command per line, each naming what it calls. `prune` stands for the check before the original's own.
  has gc || sed -i '/bit\.gc\./d' "$m"; has prune || sed -i '/bit\.refuse\.deletes/d' "$m"
  has remote || { sed -i '/bit\.remote\./d' "$m"; rm "$here/transport/cmd_remote.blood" "$here/transport/remotes.blood"; }
  for c in $(grep -hoE '^ *"[a-z-]+" => bit\.write\.' "$m" "$f" | cut -d'"' -f2 | sort -u); do has "$c" || sed -i "/^ *\"$c\" => bit\.write\./d" "$m" "$f"; done
  names=$(grep -oE '^ *"[a-z-]+" => bit\.write\.' "$f" | cut -d'"' -f2); n=$(wc -w <<< "$names")
  sed -i "s/^priv const COMMANDS: .*/priv const COMMANDS: [str; $n] = [$(sed 's/.*/"&"/' <<< "$names" | paste -sd, | sed 's/,/, /g')]/" "$f"
  if [ "$n" = 0 ]; then
    # No writing command at all: a source with the reading part and gc only. gc uses two files of the writing part's
    # library, locks and system calls; the others are in the `bit` namespaces.
    sed -i '/bit\.front\./d' "$m"; mkdir -p "$w/small/lib" "$w/small/write"; cp -r "$here"/package.* "$here/.blood" "$here/main.blood" "$here/read" "$here/transport" "$w/small/"
    for x in "$here"/lib/*.blood; do case $x in */lockfile.blood|*/sys.blood) ;; *) ! grep -q '^namespace bit' "$x" || continue;; esac; cp "$x" "$w/small/lib/"; done; here=$w/small m=$w/small/main.blood f=$m
  fi
  # Files nothing refers to any more, until none is left.
  while :; do n=0; for x in "$here"/write/*.blood; do [ -e "$x" ] || continue; ns=$(sed -n 's/^namespace //p' "$x" | head -1); grep -rq --include='*.blood' --exclude="$(basename "$x")" "${ns//./\\.}\." "$here" || { rm "$x"; n=1; }; done; [ $n = 1 ] || break; done
  for c in $WITH; do grep -q "\"$c\" =>\|bit\.$c\.\|refuse\.deletes" "$m" "$f" || { echo "build.sh: no command $c" >&2; exit 1; }; done
  echo "checked: reading commands, $WITH; from write/: $(ls "$here/write" | xargs)"
fi
(cd "$here" && blood build bit.main --emit ir -o "$w/ir")
cflags=$(sed -n 's/^cflags: //p' "$w/ir/MANIFEST.txt" | sed 's/-fPIC/-fno-pic/')
# The runtime's crash reporter costs seven system calls per start; the default signal action stays.
sed -i '/^@llvm.global_ctors = /d' "$w"/ir/*.ll
# Blood's own block cache stays. It costs 0.1 ms per start, but without it
# every thread waits for musl's one allocator lock: `add -A` on 20,000 files takes four times as long.
mkdir "$w/o"
ls "$w"/ir/*.ll | xargs -P "$(nproc)" -I{} sh -c 'clang -c '"$cflags"' -flto=full "$1" -o "$2/$(basename "$1").o"' _ {} "$w/o"
# The mark by which our tools know each other, under any path and as a copy: none starts a file that has it as
# "the original". A note is loaded with the program, so the linker puts it first in the file and strip keeps it.
printf '%s\n' '__attribute__((used, section(".note.blood.tool"), aligned(4))) static const struct { int name, text, kind; char owner[12], tool[4]; } mark = {11, 4, 1, "blood.tool", "git"};' > "$w/mark.c"
clang -c "$w/mark.c" -o "$w/o/mark.o"
m=${MUSL:-/usr/lib/x86_64-linux-musl}
clang -O2 -march=x86-64-v3 -flto=full -fuse-ld=lld -static -nostdlib -Wl,--gc-sections -Wl,-O2 -Wl,-s -Wl,--build-id=none \
  -Wl,-z,norelro -Wl,-z,noseparate-code "$m/crt1.o" "$m/crti.o" "$w"/o/*.o "$m/libc.a" "$(clang --print-libgcc-file-name)" "$m/crtn.o" -o "$out"
head -c 1024 "$out" | grep -aq blood.tool || { echo "build.sh: the mark isn't at the start of the file" >&2; exit 1; }
