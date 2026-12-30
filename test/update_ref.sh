#!/bin/bash
# update-ref: ours against real git. part = same | race | speed; kill.py does the crashes
BIT=$(realpath "${BIT:-$(cd "$(dirname "$0")/.." && pwd)/dist/git}"); T=$(cd "$(dirname "$0")" && pwd)
H=$HOME; R=${GIT:-/opt/git-2.47.3/bin/git}; O=$BIT; export HOME=/dev/shm/ur-home-$$ BLOOD_GIT_ORIGINAL=$T/original.sh GIT_CONFIG_NOSYSTEM=1 GIT_AUTHOR_NAME=a GIT_AUTHOR_EMAIL=a@b GIT_COMMITTER_NAME=' C O, Mitter.' GIT_COMMITTER_EMAIL='<c@d>' GIT_COMMITTER_DATE='1700000000 -0330' GIT_AUTHOR_DATE='1700000000 +0100'
O=$BIT; BLOOD_GIT_ORIGINAL=$T/original.sh; mkdir -p $HOME
d=$(mktemp -d /dev/shm/ur-$1.XXXX); cd $d; export HANDOFF=$d/handoff; : >$HANDOFF
make_repo(){ $R init -q -b main $1; cd $1; for i in 1 2 3; do echo $i >f; $R add f; $R commit -qm c$i; $R tag t$i; $R branch b/$i; done; $R pack-refs --all; $R branch loose; $R branch both t1; $R pack-refs --all; $R update-ref refs/heads/both t2; $R branch deep/a/b/c; $R tag -a -m x ann; $R symbolic-ref refs/heads/sym refs/heads/both; cd ..; }
snap(){ (cd $1/.git; $R for-each-ref; readlink HEAD; cat HEAD; find . -path ./objects -prune -o \( -name index -o -name 'COMMIT_EDITMSG' \) -prune -o -print | sort; cat packed-refs; find logs refs -type f | sort | while read f; do echo "== $f"; cat "$f"; done; $R fsck --strict 2>&1 | grep -v '^dangling\|^notice') 2>&1; }
case $1 in
same) make_repo base; n=0; bad=0; cd base; c1=$($R rev-parse t1) c2=$($R rev-parse t2) c3=$($R rev-parse t3) blob=$($R rev-parse t1:f) z=$(printf 0%.0s $(seq 40)); cd ..
  # LINK: with HEAD as a link to its branch, as old repositories have it.
  while IFS= read -r line; do n=$((n+1)); eval "a=(${line#LINK })"; rm -rf g o; cp -a base g; cp -a base o; case $line in LINK*) for x in g o; do ln -sfn refs/heads/main $x/.git/HEAD; done;; esac
    (cd g; $R update-ref "${a[@]}") >g.out 2>&1; echo "rc $?" >>g.out; (cd o; $O update-ref "${a[@]}") >o.out 2>&1; echo "rc $?" >>o.out; sed -i "s#$d/[go]/#/R/#g" g.out o.out; snap g >g.snap; snap o >o.snap
    cmp -s g.out o.out && cmp -s g.snap o.snap || { bad=$((bad+1)); echo "DIFF update-ref $line"; diff g.out o.out | head -5; diff g.snap o.snap | head -8; }
  done <<'L'
refs/heads/new $c1
refs/heads/new t2
refs/heads/x/y/z $c1 $z
refs/heads/main $c1
refs/heads/main $c1 $c3
refs/heads/main $c1 $c2
refs/heads/main $c3
HEAD $c1
HEAD $c3
HEAD $c1 $c3
LINK HEAD $c1
LINK HEAD $c1 $c3
LINK refs/heads/main $c1
LINK --no-deref HEAD $c1
LINK refs/heads/new $c1
-m $'  a  message\twith\n space ' HEAD $c2
-m why refs/heads/b/1 $c3
refs/heads/both $c3
refs/heads/sym $c3
--no-deref refs/heads/sym $c3
--no-deref HEAD $c1
refs/tags/t1 $c3
refs/tags/new $blob
refs/heads/bad $blob
refs/saves/orch/abc $c1
--create-reflog refs/saves/x $c1
refs/heads/b $c1
refs/heads/b/1/x $c1
refs/heads/loose/x $c1
refs/heads/deep $c1
refs/heads/deep/a $c1
-d refs/heads/b/1
-d refs/heads/both
-d refs/heads/loose
-d refs/heads/deep/a/b/c
-d refs/heads/main
-d refs/heads/none
-d refs/heads/none/such/thing
-d refs/heads/b/2 $c2
-d refs/heads/b/2 $c3
-d refs/heads/b/2 $z
-d refs/tags/ann
-d refs/tags/t3
-d refs/heads/sym
--no-deref -d refs/heads/sym
-d HEAD
refs/heads/new 1111111111111111111111111111111111111111
refs/heads/new $z
refs/heads/bad..name $c1
refs/heads/new nothing
refs/heads/x.lock $c1
L
  echo "same: $n forms, $bad differences";;
race) make_repo o; cd o; c1=$($R rev-parse t1) c2=$($R rev-parse t2); w(){ for i in $(seq 100); do $1 update-ref refs/r/$2-$i $c1 || echo "FAILED $1 $2-$i"; [ $((i%2)) = 0 ] && { $1 update-ref -d refs/r/$2-$i || echo "FAILED -d $1 $2-$i"; }; [ $((i%25)) = 0 ] && $R pack-refs --all; done; }
  # Every update writes a commit of its own. With only two values git's pack-refs can drop a newer
  # change: it removes a loose ref that holds the value it packed, even if it changed and came back.
  t=$($R rev-parse t1^{tree}); for i in 1 2; do for j in $(seq 200); do echo "commit refs/x/$i-$j
committer a <a@b> $((i*1000+j)) +0000
data 1
x
"; done; done | $R fast-import --quiet --force; $R for-each-ref --format='%(objectname)' refs/x >$d/all; $R for-each-ref --format='delete %(refname)' refs/x | $R update-ref --stdin; sed -n '1,200p' $d/all >$d/v1; sed -n '201,400p' $d/all >$d/v2
  l(){ while read c; do $1 update-ref refs/heads/loose $c 2>/dev/null; done <$d/v$2; }
  w $R a & w $O b & w $O c & w $R d & l $O 1 & l $R 2 & wait; echo "race: $($R for-each-ref refs/r | wc -l) of 200 kept refs; log lines $(wc -l <.git/logs/refs/heads/loose) chain breaks $(awk 'NR>1&&$1!=p{n++}{p=$2}END{print n+0}' .git/logs/refs/heads/loose); locks left $(find .git -name '*lock*' | wc -l); fsck $($R fsck --strict 2>&1 | grep -vc '^dangling\|^notice')"; awk 'NR>1&&$1!=p{print "BREAK after line " NR-1 ": " last "  THEN  " substr($1,1,7) " " substr($2,1,7) " " $0} {p=$2; last=substr($1,1,7) " " substr($2,1,7)}' .git/logs/refs/heads/loose | cut -c1-230;;
speed) make_repo o; cd o; c1=$($R rev-parse t1) c2=$($R rev-parse t2); for i in $(seq 3000); do echo "create refs/heads/many/$i $c1"; done | $R update-ref --stdin; $R pack-refs --all
  for g in $R $O; do hyperfine -N -w 20 -r 300 "$g update-ref refs/heads/loose $c1" 2>/dev/null | grep Time | sed 's/^/set     /'; hyperfine -N -w 5 -r 150 -p "$R update-ref refs/heads/gone $c1" "$g update-ref -d refs/heads/gone" 2>/dev/null | grep Time | sed 's/^/delete  /'; cp .git/packed-refs $d/pr; hyperfine -N -w 5 -r 60 -p "cp $d/pr .git/packed-refs" "$g update-ref -d refs/heads/many/9" 2>/dev/null | grep Time | sed 's/^/packed  /'; cp $d/pr .git/packed-refs; done;;
esac; echo "$1: $(wc -l <$HANDOFF) calls handed to the original"; [ $1 = same ] && sort $HANDOFF | cut -c1-90; cd /; rm -rf $d $HOME
