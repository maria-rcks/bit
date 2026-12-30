#!/bin/bash
# ours against real git: names, stored objects, fsck, speed
BIT=$(realpath "${BIT:-$(cd "$(dirname "$0")/.." && pwd)/dist/git}"); T=$(cd "$(dirname "$0")" && pwd)
R=${GIT:-/opt/git-2.47.3/bin/git}; export BLOOD_GIT_ORIGINAL=$R; O=$BIT
d=$(mktemp -d /dev/shm/hash.XXXX); cd $d; bad=0
$R init -q sha1; $R init -q --object-format=sha256 sha256
printf '' >e; printf 'hi' >a; printf 'hi\n' >b; head -c 70000 /dev/urandom >r; head -c 3000000 /dev/zero >z; head -c 5000000 /dev/urandom | base64 >t; printf '\0\r\n\xff' >x
for repo in sha1 sha256; do cd $d/$repo; for f in e a b r z t x; do
  for o in "" "-w"; do w=$($R hash-object --stdin <../$f); g=$($O hash-object $o --stdin <../$f); rc=$?; [ "$w" = "$g" ] && [ $rc = 0 ] || { echo "DIFF $repo $f '$o': $w / $g rc=$rc"; bad=$((bad+1)); }; done
  $R cat-file blob $w | cmp - ../$f || { echo "BAD CONTENT $repo $f"; bad=$((bad+1)); }
done; $R fsck --strict 2>&1 | grep -v '^dangling\|^notice' ; find .git/objects -name 'tmp_obj*'; find .git/objects -type f -printf '%m\n' | sort | uniq -c; done
echo "handed off:"; (cd $d; strace -f -e trace=execve $O hash-object --stdin <a 2>&1 | grep -c 'execve.*git-2.47') ; (cd $d/sha1; strace -f -e trace=execve $O hash-object -w --stdin <../a 2>&1 | grep -c 'execve.*git-2.47')
cd $d/sha1; hyperfine -N -w 20 -r 300 --input ../b "$R hash-object -w --stdin" "$O hash-object -w --stdin" 2>/dev/null | grep -E 'Time|Range|faster|times'
echo "mismatches: $bad"; rm -rf $d
