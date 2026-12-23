#!/bin/bash
# shapes.sh NAME...: builds the repositories that climb.py measures, in ~/climb/repos. Each comes plain, as `NAME`, and
# as `NAME.tuned`, with everything git has to be fast: commit graph with changed paths, multi-pack index with bitmap,
# untracked cache, file system monitor. Skips what is there. Names:
#   jq       small: 440 files, one pack                          linux    very large: 90,000 files, 1.4 million commits
#   t3code   middle: 41,000 files, one pack                      cli, git the second set, not to be looked at while tuning
#   split      t3code in 258 packs, 252 worktrees (six of them checked out), 12,000 refs of which 900 are loose
#   vite     more files than jq, 900 loose refs
set -eu
G=$HOME/climb/opp/git298/bin/git; R=$HOME/climb/repos; mkdir -p "$R"; cd "$R"
export GIT_CONFIG_NOSYSTEM=1 GIT_AUTHOR_NAME=c GIT_AUTHOR_EMAIL=c GIT_COMMITTER_NAME=c GIT_COMMITTER_EMAIL=c GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=gc.auto GIT_CONFIG_VALUE_0=0
source_of() { case $1 in jq) echo jqlang/jq;; vite) echo vitejs/vite;; cli) echo cli/cli;; git) echo git/git;; linux) echo torvalds/linux;; esac; }
edits() { # three changed files, one new file, one staged file: a working tree somebody works in
  cd "$1"; for f in $($G ls-files -- '*.c' '*.ts' '*.go' '*.md' | awk 'NR%97==5' | head -4); do echo "// changed" >> "$f"; last=$f; done; $G add -- "$last"; echo new > climb-new.txt; cd "$R"; }
split() { # the last 5,140 commits arrive in 257 fetches, each a pack of its own
  local full=$HOME/t3code; $G -C "$full" rev-list --first-parent HEAD | awk 'NR%20==1' | head -258 | tac > "$R/split.steps"
  $G init -q -b main split.part; cd split.part; $G config fetch.unpackLimit 1; $G config fetch.writeCommitGraph false
  while read -r c; do $G fetch -q --no-tags "$full" "$c:refs/heads/step"; done < "$R/split.steps"
  $G reset -q --hard refs/heads/step; $G branch -q -D step
  $G -C "$full" rev-list HEAD | awk 'NR%2==0' | head -33000 | awk '{print "create refs/remotes/origin/feature/topic-" NR " " $1}' | while read -r a b c; do $G cat-file -e "$c" 2> /dev/null && echo "$a $b $c"; done > "$R/split.refs"
  $G update-ref --stdin < "$R/split.refs"; $G pack-refs --all; $G rev-list HEAD | head -900 | awk '{print "create refs/heads/work/" NR " " $1}' | $G update-ref --stdin
  for i in $(seq 252); do $G worktree add -q $([ $((i % 42)) = 0 ] || echo --no-checkout) --detach "$R/split.trees/w$i" "HEAD~$i"; done; cd "$R"; mv split.part split; $G -C split worktree repair -q "$R"/split.trees/* > /dev/null 2>&1 || true; }
tune() { # NAME: the same repository with all of git's own caches
  local t=$1.tuned; [ -d "$t" ] && return; cp -a --reflink=auto "$1" "$t.part"; cd "$t.part"; rm -rf .git/worktrees
  $G config core.untrackedCache true; $G config core.fsmonitor true; $G config core.preloadIndex true; $G config index.threads true; $G config feature.manyFiles true; $G config index.skipHash false
  $G commit-graph write --reachable --changed-paths > /dev/null 2>&1; $G multi-pack-index write --bitmap > /dev/null 2>&1 || $G multi-pack-index write; cd "$R"; mv "$t.part" "$t"
  $G -C "$t" update-index --untracked-cache; $G -C "$t" status > /dev/null; $G -C "$t" status > /dev/null; }
rivals() { # NAME: copies for the tools that write into a repository, with jj's own index built
  [ -d "$1.jj" ] || { cp -a "$1" "$1.jj.part"; rm -rf "$1.jj.part/.git/worktrees"; (cd "$1.jj.part"; JJ_USER=c JJ_EMAIL=c "$HOME/climb/opp/jj/jj" git init --colocate > /dev/null 2>&1; JJ_USER=c JJ_EMAIL=c "$HOME/climb/opp/jj/jj" status > /dev/null 2>&1); mv "$1.jj.part" "$1.jj"; }
  [ -d "$1.sl" ] || { cp -a "$1" "$1.sl.part"; rm -rf "$1.sl.part/.git/worktrees"; (cd "$1.sl.part"; "$HOME/climb/opp/sl/sl" status > /dev/null 2>&1 || true); mv "$1.sl.part" "$1.sl"; }; }
for n in "$@"; do
  if [ ! -d "$n" ]; then
    if [ "$n" = split ]; then split; elif [ "$n" = t3code ]; then $G clone -q --no-local "$HOME/t3code" t3code.part; mv t3code.part t3code; else $G clone -q "https://github.com/$(source_of "$n")" "$n.part"; mv "$n.part" "$n"; fi
  fi
  [ -e "$n/climb-new.txt" ] || edits "$R/$n"; tune "$n"; rivals "$n"
  echo "$n: $($G -C "$n" ls-files | wc -l) files, $(ls "$n"/.git/objects/pack/*.pack | wc -l) packs, $($G -C "$n" for-each-ref | wc -l) refs, $(ls "$n/.git/worktrees" 2> /dev/null | wc -l) worktrees"
done
