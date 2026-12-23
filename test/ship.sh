#!/bin/bash
# ship.sh BIN: does everything around git keep working when BIN stands first on PATH as `git`? Made-up data; needs sudo for a private mount.
# Prints a line per check and `ALL GOOD` or the number of failures.
B=$(realpath "$1"); W=$(mktemp -d /tmp/ship.XXXXXX); mkdir "$W"/{bin,home,up,work}; cp "$B" "$W/bin/git"; R=/usr/bin/git; bad=0
printf '#!/bin/sh\necho "$*" >> %s/handed\nexec %s "$@"\n' "$W" $R > "$W/logged"; chmod +x "$W/logged"
export HOME=$W/home PATH=$W/bin:/usr/bin:/bin GIT_AUTHOR_NAME=T GIT_AUTHOR_EMAIL=t@example.com GIT_COMMITTER_NAME=T GIT_COMMITTER_EMAIL=t@example.com
is() { if [ "$2" = "$3" ]; then echo "ok   $1"; else echo "BAD  $1: got [$2], want [$3]"; bad=$((bad+1)); fi; }
same() { local a b; a=$(git "${@:2}" 2>&1; echo "exit $?"); b=$($R "${@:2}" 2>&1; echo "exit $?"); is "$1" "$a" "$b"; }
handed() { : > "$W/handed"; "$@" > /dev/null 2>&1; wc -l < "$W/handed"; }
cd "$W"; git init -q r; cd r; echo a > a.txt; git add a.txt; git commit -qm one; is "init, add, commit" "$(git log --oneline | wc -l)" 1
for h in pre-commit commit-msg post-commit post-checkout reference-transaction; do printf '#!/bin/sh\necho "%s $(command -v git)" >> %s/hooks\n' $h "$W" > .git/hooks/$h; chmod +x .git/hooks/$h; done
echo b >> a.txt; git commit -qam two; git checkout -q -b side; git update-ref refs/heads/x HEAD; is "hooks run" "$(cut -d' ' -f1 "$W/hooks" | sort -u | tr '\n' ' ')" "commit-msg post-checkout post-commit pre-commit reference-transaction "
is "inside a hook, git is the original" "$(cut -d' ' -f2 "$W/hooks" | sort -u)" "$($R --exec-path)/git"
printf '#!/bin/sh\nexit 1\n' > .git/hooks/pre-commit; echo c >> a.txt; git commit -qam three 2> /dev/null; is "a hook can refuse a commit" "$?" 1; mv .git/hooks/pre-commit "$W/"
git config alias.st 'status --short'; git config alias.hi '!echo from $PWD, git is $(git rev-parse --short HEAD)'; git config alias.log status; git config alias.deep '!git st'
same "alias" st; same "alias that runs a shell" hi; same "alias of an alias" deep; same "an alias can't replace a command" log --oneline
printf '#!/bin/sh\necho "helper: $* $(git rev-parse HEAD)"\n' > "$W/bin/git-foo"; chmod +x "$W/bin/git-foo"; same "git-foo on PATH" foo 1 '2 3'
same "help for an unknown command" nope; same "no command" ; same "version" --version; same "a failing command" show nope; mkdir sub; (cd sub; git st; $R st) | sort -u > "$W/st"; is "alias in a folder" "$(wc -l < "$W/st")" 1
GIT_DIR=$PWD/.git GIT_WORK_TREE=$PWD same "GIT_DIR and GIT_WORK_TREE" status --short
is "through a terminal, colours too" "$(TERM=xterm GIT_PAGER=cat script -qec 'git log --oneline' /dev/null | tee "$W/term" | md5sum)" "$(TERM=xterm GIT_PAGER=cat script -qec "$R log --oneline" /dev/null | md5sum)"; is "and there are colours" "$(grep -c $'\033' "$W/term" | grep -c '^[1-9]')" 1
export BLOOD_GIT_ORIGINAL=$W/logged GIT_OPTIONAL_LOCKS=0
is "the switch: unset, ours answers" "$(handed git log --oneline -1)" 0; is "BLOOD_TOOLS_OFF=1, the original answers" "$(BLOOD_TOOLS_OFF=1 handed git log --oneline -1)" 1; is "BLOOD_TOOLS_OFF=0 leaves it on" "$(BLOOD_TOOLS_OFF=0 handed git log --oneline -1)" 0
BLOOD_GIT_ORIGINAL=/nope/git git stash list 2> /dev/null; is "BLOOD_GIT_ORIGINAL names nothing: exit 127" "$?" 127
BLOOD_GIT_ORIGINAL=$W/bin/git timeout 5 git stash list; is "BLOOD_GIT_ORIGINAL names us: the usual original" "$?" 0; unset BLOOD_GIT_ORIGINAL GIT_OPTIONAL_LOCKS
cat > "$W/try.sh" <<'T'
cd $1/r; export HOME=$1/home PATH=$1/bin:/usr/bin:/bin; git rev-parse HEAD > /dev/null 2>&1; a=$?; timeout 5 git stash list 2> $1/err; echo "$a $? $(grep -c 'original git was not found' $1/err)"
T
cat > "$W/gone.sh" <<'T'
mount -t overlay overlay -o lowerdir=/usr/bin,upperdir=$1/up,workdir=$1/work /usr/bin || exit 9; mv /usr/bin/git /usr/bin/git.away; as() { su $2 -s /bin/bash -c "bash $1/try.sh $1"; }
as $1 $2; cp $1/bin/git /usr/bin/git; as $1 $2; printf '#!/bin/sh\nexec git "$@"\n' > /usr/bin/git; as $1 $2
T
i=0; while read -r line; do i=$((i+1)); is "$(sed -n ${i}p <<< $'original gone\nthe original is a copy of us\nthe original is a script that starts git from PATH'): ours answers, the rest is a clear error" "$line" "0 127 1"; done < <(sudo unshare -m bash "$W/gone.sh" "$W" "$(id -un)" 2>&1)
is "all three were tried" $i 3; [ $bad = 0 ] && echo "ALL GOOD" || echo "$bad FAILED"; exit $((bad > 0))
