#!/bin/bash
# gc --auto on a fresh copy of the hard case: how fast it gives the terminal back, two at once, and commits during it.
BIT=$(realpath "${BIT:-$(cd "$(dirname "$0")/../.." && pwd)/dist/git}"); T=$(cd "$(dirname "$0")" && pwd)
export HOME=/tmp/nohome BLOOD_GIT_ORIGINAL=${GIT:-/opt/git-2.47.3/bin/git} GIT_AUTHOR_NAME=a GIT_AUTHOR_EMAIL=a@example.com GIT_COMMITTER_NAME=a GIT_COMMITTER_EMAIL=a@example.com; H=$HOME; G=${GIT:-/opt/git-2.47.3/bin/git}; O=$BIT; R=$H/run/auto
rm -rf $R; cp -a $H/bit-case/repo $R; $G -C $R config --unset gc.auto; cd $R; s=$(date +%s.%N); t() { printf '%6.2f s  ' $(echo "$(date +%s.%N) - $s" | bc); }
unset GIT_AUTHOR_NAME GIT_AUTHOR_EMAIL GIT_COMMITTER_NAME GIT_COMMITTER_EMAIL; $G config user.name a; $G config user.email a@example.com
$O maintenance run --auto 2>&1 < /dev/null; t; echo "first call back, rc $?"; sleep .3; cat .git/gc.pid; echo
$O gc --auto --quiet; t; echo "second call back, rc $?"; $O gc --quiet 2>&1 | head -2; t; echo "a third by hand"
n=0; while [ -f .git/gc.pid ]; do n=$((n+1)); echo $n >> busy.txt; $G -c gc.auto=0 add busy.txt && $G -c gc.auto=0 commit -qm "busy $n" || echo "commit $n failed"; done; t; echo "gc done, $n commits made meanwhile"
$G count-objects -v | tr '\n' ' '; echo; $G log --oneline -n $n | wc -l; $G fsck --connectivity-only 2>&1 | grep -v dangling; echo "fsck rc ${PIPESTATUS[0]}"; find .git -name '*.lock' -o -name 'tmp_*' | head
s=$(date +%s.%N); $O gc --auto; t; echo "auto again: nothing to do"
