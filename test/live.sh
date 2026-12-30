#!/bin/bash
# live.sh BIN: which calls BIN answers itself and which go to git, and whether the answers are the same. Made-up data.
B=$(realpath "$1"); W=$(mktemp -d); trap 'rm -rf "$W"' EXIT; R=${GIT:-/opt/git-2.47.3/bin/git}; bad=0; [ -x "$R" ] || { echo "live.sh: no git at $R; name one with GIT" >&2; exit 1; }; cd "$W" || exit 1; mkdir -p up/bin
printf '#!/bin/sh\necho "$1" >> %s/handed\nexec %s "$@"\n' "$W" $R > up/bin/git; chmod +x up/bin/git; ln -s "${R%/bin/git}/share" up/share
export HOME=$W GIT_CONFIG_NOSYSTEM=1 BLOOD_GIT_ORIGINAL=$W/up/bin/git GIT_EDITOR=true GIT_{AUTHOR,COMMITTER}_NAME=a GIT_{AUTHOR,COMMITTER}_EMAIL=a@b; unset BLOOD_GIT_SLOW
# Everything happens in W, or nothing does: without its folder this would go on in the one above.
fresh() { cd "$W" || exit 1; rm -rf "$W/r" "$W/w2" "$W/c2"; $R init -q -b main r && cd "$W/r" || exit 1; mkdir d; for f in a b d/e; do echo $f > $f; done; $R add -A; $R commit -qm one; $R branch side; $R branch old; $R tag v0; echo two > b; $R commit -qam two; echo local >> a; $R diff > ../p; $R branch -q other side; }
# The first call that is not a background step decides.
t() { local want=$1 made=$2; shift 2; fresh; eval "$made"; : > ../handed; "$B" "$@" > ../out 2>&1; local s=$? got=ours; grep -qx -- "${3:-$1}\|$1\|-C\|-c" ../handed && got=git; cd "$W" || exit 1; [ $got = $want ] || { bad=$((bad+1)); echo "BAD  $* : $got, wanted $want"; }; [ $s -lt 2 ] || [ $want = git ] || { bad=$((bad+1)); echo "BAD  $* : exit $s: $(head -c 200 out)"; }; }
for f in 'init' 'init new' 'commit -qam x' 'commit -m x --allow-empty' 'commit' 'restore a' 'restore --staged a' 'restore --staged .' 'restore a b' 'tag v1' 'tag -a v1 -m x' 'tag -d v0' 'branch n' 'branch -f side main' 'branch -d side' 'branch -D old' 'stash' 'stash push -u' 'update-ref refs/heads/x HEAD' 'update-ref -d refs/heads/old' 'add -A' 'write-tree' 'read-tree HEAD'; do t ours '$R add a' $f; done
# The same rename appears as a deletion, an addition or a pair depending on the paths.
for args in '--porcelain -- a' '--porcelain -- b' '--porcelain -- d/' '--porcelain=v1 -z -- b d' '-sz -uall -- d/e' '-szu -- b d'; do
  t ours 'mv b "d/new name"; $R add -A -- b d; $R rm -q --cached d/e' status $args
  $R -C r status $args | cmp - out || { echo "BAD  status $args"; bad=$((bad+1)); }
done
t ours 'mv b "d/new name"; $R add -A -- b d' -C d status -zsuno
$R -C r/d status -zsuno | cmp - out || { echo "BAD  -C d status -zsuno"; bad=$((bad+1)); }
# With -z, names start at the root even when short follows porcelain in a subdirectory.
for args in '--porcelain -sz' '--porcelain -zs' '--porcelain -s -z' '-sz --porcelain' \
            '-szuall' '--porcelain -zsuall' '-uno -szuall' '-zsuall -uno' \
            '-szu' '--porcelain -zsu' '-zsu --porcelain' '-uno -szu' '-zsu -uno' \
            '-uall -szunormal' '-uno -zsunormal' '-b -szunormal' '--porcelain -zsunormal' \
            '-szunormal --porcelain' '-zsunormal -uall' '-szunormal -uno' \
            '-zu' '--branch -zuall' '-zuno -b' '-uall -zunormal' '--porcelain -zu' '-zu -uno' \
            '-bzu' '-zbu' '--porcelain -bzuall' '-zbuall --porcelain' '-bzuno' '-zbuno' \
            '-uall -bzunormal' '-uno -zbunormal' '-bzuno -uall' '-zbu -uno' \
            '-sbzuall' '--porcelain -szbu' '-bszuno --porcelain' '-uall -bzsunormal' \
            '-uno -zbsuall' '-zsbuno -u' \
            '-sbz' '--porcelain -szb' '-bsz --porcelain' '-bzs -uall' '-zbs' '-zsb' '-bz' '-zb'; do
  t ours 'echo local >> d/e; mkdir d/new; touch "d/new/a file" outside' -C d status $args -- ..
  $R -C r/d status $args -- .. | cmp - out || { echo "BAD  -C d status $args -- .."; bad=$((bad+1)); }
done
# A plain path also reports the deleted indexed file. A trailing slash selects just the directory.
for args in '--porcelain -- a/' '--porcelain -- a/sub' '--porcelain -uall -- a/' '-sz -uall -- a/ b' '--porcelain -z -uall -- d' \
            '--porcelain -uall -- a' '--porcelain -z -uall -- a b' '--porcelain -uall -- a a/sub'; do
  t ours 'mv a aa; mkdir -p a/sub; touch "a/sub/new file" a/skip.log; echo "*.log" >> .git/info/exclude; mv d dd; touch d' status $args
  $R -C r status $args | cmp - out || { echo "BAD  status $args"; bad=$((bad+1)); }
done
t git 'mv a aa; $R init -q a' status --porcelain -uall -- a
# The last -u mode decides whether to omit, group or list the nested files.
for args in '-suall' '-sbuall -z' '-uno -suall' '-sbuall -uno' '-b -suall' \
            '-su' '-sbu' '-uno -sbu -z' '-su -uno' '-b -su' \
            '-bsu' '-bsuall -z' '-uno -bsu' '-bsuall -uno' \
            '-uall -sunormal' '-uno -sbunormal' '-bsunormal -z' '-sunormal -uall' \
            '--no-untracked-files --short' '-s -uall --no-untracked-files' '-s --no-untracked-files -uall' \
            '--porcelain -z -uno --no-untracked-files'; do
  t ours 'mkdir -p d/new/sub; touch "d/new/sub/a file" d/new/sub/skip.log; echo "*.log" > d/.gitignore' status $args -- d
  $R -C r status $args -- d | cmp - out || { echo "BAD  status $args -- d"; bad=$((bad+1)); }
done
t ours '$R config status.showUntrackedFiles all' status -s --no-untracked-files -- d
$R -C r status -s --no-untracked-files -- d 2>&1 | cmp - out || { echo "BAD  status -s --no-untracked-files -- d"; bad=$((bad+1)); }
t git '' status -s --no-untracked-files=no -- d
t ours 'touch -- -su -sbu -szu -zsu' status -s -- -su -sbu -szu -zsu
$R -C r status -s -- -su -sbu -szu -zsu | cmp - out || { echo "BAD  status -s -- -su -sbu -szu -zsu"; bad=$((bad+1)); }
t ours '' status -su
$R -C r status -su 2>&1 | cmp - out || { echo "BAD  status -su"; bad=$((bad+1)); }
t ours '' status -sbu
$R -C r status -sbu 2>&1 | cmp - out || { echo "BAD  status -sbu"; bad=$((bad+1)); }
for args in '-sbuall' '-bsu' '-bsuall -z' '-sbunormal' '-b -zsunormal' '-sbz' '--branch -zu' '-zbu' '-sbzuall'; do
  t git '$R init -q d/nested' status $args -- d
  $R -C r status $args -- d | cmp - out || { echo "BAD  nested status $args -- d"; bad=$((bad+1)); }
done
t git '' status -suallz -- d
t git '' status -bsunormalx -- d
t git '' status -szunormalx -- d
t git '' status -zub -- d
t git '' status -bzunox -- d
t git '' status -sbzuallz -- d
t git '' status -sbzx -- d
# -bu changes the branch and untracked options without selecting a format.
# Exercise the native whole-tree comparison even on this small repository.
for args in '-bu' '-buno' '-buall' '-bunormal' '--porcelain=v1 -buno' '--porcelain=v1 -buall' '--porcelain=v1 -bunormal'; do
  BLOOD_GIT_SLOW=1 t ours 'echo local >> d/e; mkdir d/new; touch "d/new/a file" "outside file"' -C d status $args
  $R -C r/d status $args | cmp - out || { echo "BAD  -C d status $args"; bad=$((bad+1)); }
done
t ours '' status -buno
$R -C r status -buno 2>&1 | cmp - out || { echo "BAD  status -buno"; bad=$((bad+1)); }
t git '' status --porcelain=v1 -buallz -- d
# The last branch flag controls the short header, including in NUL-delimited porcelain.
for args in '-sb --no-branch' '--porcelain -b --no-branch -z' '-sb --no-branch --branch' '--no-branch -sb'; do
  BLOOD_GIT_SLOW=1 t ours 'echo local >> d/e; touch "d/new file"' -C d status $args
  $R -C r/d status $args | cmp - out || { echo "BAD  -C d status $args"; bad=$((bad+1)); }
done
t git '' status -sb --no-branch=1 -- d
# Tracked-only status reports the staged and unstaged edits and both deletions.
for args in '--porcelain -uno' '--porcelain=v1 -z --untracked-files=no' '-sb -uno' '--short -uno -z' \
            '-suno' '-uall -suno -z' '-suno -uall -- b' \
            '-szuno' '-uall -zsuno' '-szuno -uall -- b' '-sbuno' '-uall -bsuno -z' '-sbuno -uall -- b'; do
  t ours '$R add a; echo again >> a; mv b bb; mkdir -p b/sub; touch b/sub/new; rm d/e' status $args
  $R -C r status $args | cmp - out || { echo "BAD  status $args"; bad=$((bad+1)); }
done
for args in '-bsuno' '-z -sbuno' '-sbz -uno' '--porcelain -suno' '-suno --porcelain' \
            '-sb --no-branch -uno' '--porcelain -b --no-branch -z -b -- ..' \
            '--porcelain -bsu -- ..' '-bsuall --porcelain -- ..' \
            '--porcelain -bsunormal -- ..' '-sunormal --porcelain -- ..'; do
  t ours '$R update-ref --no-deref HEAD "$($R rev-parse HEAD)"; touch d/unknown' -C d status $args
  $R -C r/d status $args | cmp - out || { echo "BAD  -C d status $args"; bad=$((bad+1)); }
done
t ours '$R symbolic-ref HEAD refs/heads/unborn' status -sbuno -z
$R -C r status -sbuno -z | cmp - out || { echo "BAD  unborn status -sbuno -z"; bad=$((bad+1)); }
t ours '$R symbolic-ref HEAD refs/heads/unborn' status -sbuno --no-branch
$R -C r status -sbuno --no-branch 2>&1 | cmp - out || { echo "BAD  status -sbuno --no-branch"; bad=$((bad+1)); }
t git '' status -sunox
t git '' status -bsunox
t git '' status -szunox
t git 'mv a aa; ln -s b a' status --porcelain -uno
t ours '$R config status.relativePaths false' status --short -uno
$R -C r status --short -uno 2>&1 | cmp - out || { echo "BAD  status --short -uno"; bad=$((bad+1)); }
t git '$R config core.trustctime false' status --porcelain -uno
t git '$R config core.checkStat minimal' status -s -uno
# The same packed blob can appear under both revisions. Keep each match and its revision prefix.
t ours '$R repack -adq' grep -n . HEAD HEAD~1
$R -C r grep -n . HEAD HEAD~1 | cmp - out || { echo "BAD  grep -n . HEAD HEAD~1"; bad=$((bad+1)); }
# A loose store needs no pack directory, but both blobs must be present.
t ours 'rmdir .git/objects/pack' diff --stat HEAD~1 HEAD
$R -C r diff --stat HEAD~1 HEAD | cmp - out || { echo "BAD  loose diff --stat"; bad=$((bad+1)); }
t git 'rmdir .git/objects/pack; oid=$($R rev-parse HEAD:b); mv ".git/objects/${oid:0:2}/${oid:2}" ../hidden' diff --stat HEAD~1 HEAD
t git 'rmdir .git/objects/pack; ln -s missing .git/objects/pack' diff --stat HEAD~1 HEAD
# Alternate small blobs with a loose blob that expands well past the initial buffer.
t ours 'printf "repeat\n%.0s" {1..8192} > b; echo end >> d/e; $R commit -qam large; rmdir .git/objects/pack' diff --stat HEAD~1 HEAD
$R -C r diff --stat HEAD~1 HEAD | cmp - out || { echo "BAD  large loose diff --stat"; bad=$((bad+1)); }
# A packed delta and its base must still print in the requested order.
for revs in 'HEAD~1 HEAD' 'HEAD HEAD~1'; do
  t ours 'seq 1 200 > a; $R commit -qam base; echo end >> a; $R commit -qam edit; $R repack -adq' diff --stat -p $revs
  $R -C r diff --stat -p $revs | cmp - out || { echo "BAD  diff --stat -p $revs"; bad=$((bad+1)); }
done
# The same tree pair as a delta in one pack and as two trees in different packs.
for layout in single midx split; do
  for revs in 'HEAD~1 HEAD' 'HEAD HEAD~1'; do
    t ours 'for i in {1..64}; do echo "$i" > "d/f$i"; done; $R add d; $R commit -qm base
      if [ "$layout" = split ]; then $R repack -adqf --threads=1 || exit 1; fi
      $R rm -q d/f7; echo new > d/added; echo edit >> d/f8; $R add d; $R commit -qm edit
      $R repack -dqf --threads=1 || exit 1
      if [ "$layout" != single ]; then $R multi-pack-index write || exit 1; fi' diff --name-status -z $revs
    $R -C r diff --name-status -z $revs | cmp - out || { echo "BAD  $layout trees $revs"; bad=$((bad+1)); }
  done
done
# Keep path order across unchanged runs, insertions, deletions and many packed pairs.
t ours 'for i in {1..96}; do printf "%s\n" {1..160} "$i" > "d/f$i"; done; $R add d; $R commit -qm base
  for i in {1..96}; do echo edit >> "d/f$i"; done
  $R rm -q b; echo new > d/added; $R add d; $R commit -qm edit; $R repack -adqf --window=2 --threads=1' diff --stat -p HEAD~1 HEAD
$R -C r diff --stat -p HEAD~1 HEAD | cmp - out || { echo "BAD  packed pairs"; bad=$((bad+1)); }
# Each side has its own pack and delta bases. The added and deleted files
# make the position of a blob differ from the position of its change.
for revs in 'HEAD~1 HEAD' 'HEAD HEAD~1'; do
  t ours 'for i in {1..96}; do seq 1 "$((160 + i))" > "d/f$i"; done; $R add d; $R commit -qm base
    $R repack -adqf --window=2 --threads=1 || exit 1
    for i in {1..96}; do echo "edit $i" >> "d/f$i"; done
    $R rm -q b; echo new > d/added; $R add d; $R commit -qm edit
    $R repack -dqf --window=2 --threads=1 && $R multi-pack-index write || exit 1' diff --stat -p --full-index $revs
  $R -C r diff --stat -p --full-index $revs | cmp - out || { echo "BAD  split packed blobs $revs"; bad=$((bad+1)); }
done
t ours '$R checkout -q a' apply ../p
for f in 'switch -q old' 'switch -c n' 'checkout -q old' 'checkout -b n' 'checkout -- a' 'merge side' 'merge --no-edit other'; do t ours '$R checkout -q a' $f; done
for f in 'restore .' 'restore d' 'checkout -- .' 'reset -q' 'reset --hard' 'reset --hard HEAD~1' 'reset --soft HEAD~1' 'merge-file a b a'; do t ours '$R add a' $f; done
for f in 'reset' 'stash list' 'stash clear' 'branch -m side n' 'clone . ../c2' 'fetch' 'worktree list' 'worktree prune' 'cherry-pick side' 'rebase side' 'revert --no-edit HEAD' 'clean -fd' 'rm b' 'mv b c' 'merge-base-x' 'push' 'config user.name x' 'gc-x'; do t git '' $f; done
# git makes the worktree's own files, ours fills it.
t git '' worktree add ../w2 side
echo "live: $bad calls went elsewhere"; [ $bad = 0 ]
