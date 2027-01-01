#!/bin/bash
# suite.sh [JOBS] [GLOB...]: git's own tests against bit. Prints the scripts that fail and the sum.
# This isn't a measure of bit: with GIT_TEST_EXEC_PATH set it hands most calls to the original. Only a run with the original hidden counts.
cd "$(dirname "$0")"; export BIT=${BIT:-$(realpath ../dist/git)}; j=${1:-$(nproc)}; shift; o=$(mktemp -d); mkdir "$o/bin"; export o
printf '#!/bin/sh\nexec "%s" "$@"\n' "$BIT" > "$o/bin/git"; chmod +x "$o/bin/git"; ln -s /opt/git-2.47.3/bin/git-* /opt/git-2.47.3/bin/scalar "$o/bin/"; cd ~/src/git-2.47.3/t || exit 1; [ $# -gt 0 ] || set -- 't[0-9]*.sh'
export GIT_TEST_INSTALLED=$o/bin GIT_TEST_EXEC_PATH=/opt/git-2.47.3/libexec/git-core BLOOD_GIT_ORIGINAL=${GIT:-/opt/git-2.47.3/bin/git} BLOOD_GIT_SLOW=1 TEST_NO_MALLOC_CHECK=1
ls $@ | xargs -P "$j" -I{} sh -c 'b=${1%.sh}; timeout 900 bash "./$1" --root="$o/trash-$b" > "$o/$b.tap" 2>&1; echo "$b $? $(grep -c "^ok " "$o/$b.tap") $(grep "^not ok " "$o/$b.tap" | grep -vc "# TODO")" >> "$o/summary"' _ {}
awk '$2 != 0 || $4 != 0 { print } { ok += $3; bad += $4 } END { print NR " scripts, " ok " passed, " bad " failed" }' "$o/summary"
