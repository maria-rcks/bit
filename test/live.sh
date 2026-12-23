#!/bin/bash
# live.sh BIN: which calls BIN answers itself and which go to git, for the file `build.sh OUT live` makes. Made-up data.
B=$(realpath "$1"); W=$(mktemp -d); trap 'rm -rf "$W"' EXIT; R=/opt/git-2.47.3/bin/git; bad=0; cd "$W"; mkdir -p up/bin
printf '#!/bin/sh\necho "$1" >> %s/handed\nexec %s "$@"\n' "$W" $R > up/bin/git; chmod +x up/bin/git; ln -s "${R%/bin/git}/share" up/share
export HOME=$W GIT_CONFIG_NOSYSTEM=1 BLOOD_GIT_ORIGINAL=$W/up/bin/git GIT_EDITOR=true GIT_{AUTHOR,COMMITTER}_NAME=a GIT_{AUTHOR,COMMITTER}_EMAIL=a@b; unset BLOOD_GIT_SLOW
fresh() { rm -rf r w2 c2; $R init -q -b main r; cd r; mkdir d; for f in a b d/e; do echo $f > $f; done; $R add -A; $R commit -qm one; $R branch side; $R branch old; $R tag v0; echo two > b; $R commit -qam two; echo local >> a; $R diff > ../p; }
# The first call that is not a background step decides.
t() { local want=$1 made=$2; shift 2; fresh; eval "$made"; : > ../handed; "$B" "$@" > ../out 2>&1; local s=$? got=ours; grep -qx -- "${3:-$1}\|$1\|-C\|-c" ../handed && got=git; cd ..; [ $got = $want ] || { bad=$((bad+1)); echo "BAD  $* : $got, wanted $want"; }; [ $s -lt 2 ] || [ $want = git ] || { bad=$((bad+1)); echo "BAD  $* : exit $s: $(head -c 200 out)"; }; }
for f in 'init' 'init new' 'commit -qam x' 'commit -m x --allow-empty' 'commit' 'restore a' 'restore --staged a' 'restore --staged .' 'restore a b' 'tag v1' 'tag -a v1 -m x' 'tag -d v0' 'branch n' 'branch -f side main' 'update-ref refs/heads/x HEAD' 'update-ref -d refs/heads/old' 'add -A' 'write-tree' 'read-tree HEAD'; do t ours '$R add a' $f; done
t ours '$R checkout -q a' apply ../p
for f in 'switch side' 'switch -c n' 'checkout side' 'checkout -b n' 'checkout -- a' 'checkout -- .' 'reset' 'reset -q' 'reset --hard' 'reset --hard HEAD~1' 'reset --soft HEAD~1' 'merge side' 'merge --ff-only side' 'stash' 'stash pop' 'stash list' 'branch -d side' 'branch -D old' 'branch -m side n' 'restore .' 'restore d' 'clone . ../c2' 'fetch' 'worktree list' 'worktree prune' 'cherry-pick side' 'rebase side' 'revert --no-edit HEAD' 'clean -fd' 'rm b' 'mv b c' 'merge-file a b a' 'merge-base-x' 'push' 'config user.name x' 'gc-x'; do t git '' $f; done
# git makes the worktree's own files, ours fills it.
t git '' worktree add ../w2 side
echo "live: $bad calls went elsewhere"; [ $bad = 0 ]
