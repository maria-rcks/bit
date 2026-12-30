#!/bin/bash
# write-tree: ours against real git. part = same | race | speed; kill.py does the crashes
BIT=$(realpath "${BIT:-$(cd "$(dirname "$0")/.." && pwd)/dist/git}"); T=$(cd "$(dirname "$0")" && pwd)
R=${GIT:-/opt/git-2.47.3/bin/git}; O=$BIT; export BLOOD_GIT_ORIGINAL=$T/original.sh GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null HOME=/nonexistent GIT_AUTHOR_NAME=a GIT_AUTHOR_EMAIL=a@b GIT_COMMITTER_NAME=a GIT_COMMITTER_EMAIL=a@b
d=$(mktemp -d /dev/shm/wt-$1.XXXX); cd $d; export HANDOFF=$d/handoff; : >$HANDOFF
tree(){ mkdir -p a/b/c a-b d; for i in 1 2 3; do echo $i$1 >a/b/f$i; echo $i$1 >a/b/c/g$i; echo $i >d/h$i; done; echo x >a.x; echo y$1 >a-b/z; echo r >run; chmod +x run; ln -sf d lnk; printf q >$'caf\xc3\xa9'; }
case $1 in
same) n=0; bad=0
  both(){ n=$((n+1)); rm -rf $d/g; cp -a $d/o $d/g; (cd $d/g; $R write-tree $2 >$d/g.out 2>$d/g.err; echo $? >$d/g.rc); (cd $d/o; $O write-tree $2 >$d/o.out 2>$d/o.err; echo $? >$d/o.rc)
    sed -i "s#$d/[go]/#/R/#" $d/?.err; for x in out err rc; do cmp -s $d/g.$x $d/o.$x || { bad=$((bad+1)); echo "DIFF $h $1 $x:"; head -3 $d/g.$x $d/o.$x; }; done
    cmp -s $d/g/.git/index $d/o/.git/index || { bad=$((bad+1)); echo "DIFF $h $1 index"; }
    diff <(cd $d/g/.git/objects; find . -type f | sort) <(cd $d/o/.git/objects; find . -type f | sort) >$d/dd || { bad=$((bad+1)); echo "DIFF $h $1 objects"; head -4 $d/dd; }
    f=$(diff <($R -C $d/g fsck --strict 2>&1 | sort) <($R -C $d/o fsck --strict 2>&1 | sort)); [ -z "$f" ] || { bad=$((bad+1)); echo "FSCK $h $1: $f" | head -3; }; }
  for h in sha1 sha256; do rm -rf o; $R init -q --object-format=$h o; cd o; both empty; tree; $R add -A; both fresh; both again; echo n >a/b/new; $R add a/b/new; both nested; $R commit -qm 1; echo m >>a.x; $R add a.x; both root
    $R rm -q --cached a/b/c/g1; both removed; echo i >ita; mkdir -p ita2/x; echo i >ita2/x/y; $R add -N ita ita2; both intent; $R reset -q --hard; $R update-index --add --cacheinfo 100644,$($R hash-object --stdin <<<nothere),gone; both missing; both missing-ok --missing-ok; $R reset -q --hard
    $R update-index --index-version 4; echo v >v4; $R add v4; both v4; $R commit -qm 2; $R checkout -q -b s; echo s >d/h1; $R commit -qam s; $R checkout -q -; echo t >d/h1; $R commit -qam t; $R merge s >/dev/null 2>&1; both unmerged; $R reset -q --hard; $R gc -q; echo p >p; $R add p; both packed; touch .git/index.lock; echo q>q; both locked; rm .git/index.lock
    for where in . a/b; do echo u$where >u; $R add u; $R write-tree >/dev/null; echo w >a/b/w$RANDOM; $R add a/b; rm -rf $d/g; cp -a $d/o $d/g; for s in g o; do chmod -R a-w $d/$s/.git/objects; [ $s = g ] && G=$R || G=$O; (cd $d/$s/$where; $G write-tree; echo "rc $?"; echo $RANDOM$h | $G hash-object -w --stdin; echo "rc $?") >$d/$s.un 2>&1; chmod -R u+w $d/$s/.git/objects; done; n=$((n+1)); cmp $d/g.un $d/o.un || { bad=$((bad+1)); echo "DIFF $h unwritable from $where"; diff $d/g.un $d/o.un; }; done; cd ..; done
  cd $d/o; echo z >zz; $R add zz; GIT_INDEX_FILE=$d/alt $R read-tree HEAD; a=$(GIT_INDEX_FILE=$d/alt $O write-tree); [ "$a" = "$($R rev-parse HEAD^{tree})" ] || { echo "DIFF alt index"; bad=$((bad+1)); }
  echo "same: $n states, $bad differences";;
race) $R init -q o; cd o; tree; $R add -A; $R commit -qm 1; w(){ for i in $(seq 150); do echo $1$i >f$1$i; until $R add f$1$i 2>/dev/null; do :; done; done; }; o(){ for i in $(seq 150); do $O write-tree >/dev/null 2>$d/e$1 || grep -q 'File exists' $d/e$1 || cat $d/e$1; done; }
  w x & w y & o 1 & o 2 & o 3 & wait; echo "race: $($R ls-files | grep -c '^f') of 300 adds kept; locks left: $(ls -A .git | grep -c lock); fsck: $($R fsck --strict 2>&1 | grep -vc '^dangling\|^notice')";;
speed) $R init -q o; cd o; for i in $(seq 200); do mkdir d$i; for j in $(seq 100); do echo $i.$j >d$i/some-file-name-$j.ts; done; done; $R add -A; $R commit -qm big; echo x >d7/new; $R add d7/new; cp .git/index $d/stale
  for g in "$R" "$O"; do hyperfine -N -w 5 -r 50 "$g write-tree" 2>/dev/null | grep Time | sed 's/^/ready  /'; hyperfine -N -w 5 -r 50 -p "cp $d/stale .git/index" "$g write-tree" 2>/dev/null | grep Time | sed 's/^/stale  /'; done
  rm -rf $d/s; $R init -q $d/s; cd $d/s; echo a >a; $R add a; cp .git/index $d/small; for g in "$R" "$O"; do hyperfine -N -w 20 -r 300 -p "cp $d/small .git/index" "$g write-tree" 2>/dev/null | grep Time | sed 's/^/small  /'; done;;
esac; echo "$1: $(wc -l <$HANDOFF) calls handed to the original (want 0)"; cd /; rm -rf $d
