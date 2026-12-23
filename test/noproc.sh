#!/bin/bash
# noproc.sh [GIT]: a system without /proc, where the program can't know its own file, and one with a copy of it where the original git should be. What it can't do
# has to end there, not start itself again and again.
g=$(realpath "${1:-${BIT:-$(dirname "$0")/../dist/git}}"); d=$(mktemp -d); mkdir -p "$d/bin" "$d/usr/bin" "$d/r"; cp "$g" "$d/bin/git"; ln "$d/bin/git" "$d/usr/bin/git"; bad=0
t() { want=$1; shift; timeout -s KILL 5 unshare -rm chroot "$d" "$@" > "$d/out" 2>&1; got=$?; if [ $got = "$want" ]; then echo "ok   $*: $got"; else echo "WRONG $*: $got, not $want: $(head -c 200 "$d/out")"; bad=1; fi; }
t 127 /bin/git frobnicate; t 127 /usr/bin/git push; BLOOD_GIT_ORIGINAL=/usr/bin/git t 127 /bin/git push
# With /proc, and a second copy that is another file.
t() { want=$1; shift; timeout -s KILL 5 unshare -rmpf --kill-child --mount-proc sh -c 'mkdir -p "$0/proc" && mount --rbind /proc "$0/proc" && exec chroot "$0" "$@"' "$d" "$@" > "$d/out" 2>&1; got=$?; if [ $got = "$want" ]; then echo "ok   a copy, $*: $got"; else echo "WRONG a copy, $*: $got, not $want: $(head -c 200 "$d/out")"; bad=1; fi; }
mkdir -p "$d/usr/local/bin"; cp "$g" "$d/usr/local/bin/git"; t 127 /bin/git push; t 127 /usr/local/bin/git push; BLOOD_GIT_ORIGINAL=/usr/local/bin/git t 127 /bin/git push
[ $bad = 0 ] && echo "ALL GOOD"
