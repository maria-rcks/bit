#!/bin/bash
# gc on a full disk, without permission, and stopped by SIGTERM. Nothing may be lost or left behind.
BIT=$(realpath "${BIT:-$(cd "$(dirname "$0")/../.." && pwd)/dist/git}"); T=$(cd "$(dirname "$0")" && pwd)
export HOME=/tmp/nohome BLOOD_GIT_ORIGINAL=${GIT:-/opt/git-2.47.3/bin/git}; G=${GIT:-/opt/git-2.47.3/bin/git}; O=$BIT; B=/dev/shm/hardbase; mkdir -p $HOME
rm -rf $B; $G init -q $B; cd $B; $G config gc.auto 0; $G config fetch.unpackLimit 1000000; $G config user.name a; $G config user.email a@example.com
T=$($G -C $HOME/bit-case/src.git rev-list --skip=70000 -n1 HEAD); $G fetch -q $HOME/bit-case/src.git $T 2>/dev/null || $G fetch -q $HOME/bit-case/src.git HEAD~70000 2>/dev/null
[ -f .git/FETCH_HEAD ] || { $G -C $HOME/bit-case/src.git branch -f hardtip $T; $G fetch -q $HOME/bit-case/src.git hardtip; }
$G update-ref refs/heads/master FETCH_HEAD; $G reset -q --hard; for i in $(seq 300); do echo $i | $G hash-object -w --stdin; done > /dev/null; $G config --unset gc.auto
ids() { $G -C $1 cat-file --batch-all-objects --batch-check | sort; }; ids $B > /tmp/hb; echo "objects $(wc -l < /tmp/hb), $(du -sm $B | cut -f1) MB"
check() { ids $1 | cmp -s - /tmp/hb && echo "  same objects" || echo "  OBJECTS DIFFER"; $G -C $1 fsck --connectivity-only >/dev/null 2>&1; echo "  fsck rc $?, left: $(find $1/.git -name '*.lock' -o -name 'tmp_*' -o -name gc.pid | wc -l)"; }
full() { m=/tmp/full$1; sudo umount $m 2>/dev/null; mkdir -p $m; sudo mount -t tmpfs -o size=$(( $(du -sm $B | cut -f1) + $1 ))m,uid=$(id -u) tmpfs $m && cp -a $B $m/r && cd $m/r && $O gc 2>/tmp/e$1 >/dev/null; r=$?; echo "full disk with $1 MB spare: rc $r $(head -c 200 /tmp/e$1)
$(check $m/r)"; cd /; sudo umount $m; }
term() { d=/dev/shm/term$1; rm -rf $d; cp -a $B $d; cd $d; setsid $O gc 2>/tmp/t$1 & sleep 0.$1; k=$(cat $d/.git/gc.pid 2>/dev/null | cut -d' ' -f1); s=$(date +%s%N); [ -n "$k" ] && kill -TERM $k; wait $! 2>/dev/null; r=$?; echo "SIGTERM after 0.$1 s: rc $r, stopped in $(( ($(date +%s%N)-s)/1000000 )) ms
$(sleep .1; check $d)"; rm -rf $d; }
deny() { d=/dev/shm/deny; sudo rm -rf $d; cp -a $B $d; chmod 555 $d/.git/objects/pack; cd $d; $O gc 2>/tmp/dn >/dev/null; echo "pack folder read-only: rc $? $(head -c 200 /tmp/dn)"; chmod 755 $d/.git/objects/pack; check $d; rm -rf $d; }
for x in 1 3 6 12; do full $x & done; for x in 05 15 30 60; do term $x & done; deny & wait; rm -rf $B
