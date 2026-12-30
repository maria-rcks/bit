#!/bin/bash
# speed.sh [FOLDER]: commit, checkout, switch, restore and saving a working tree beside the index on 20,000 files, git then ours
BIT=$(realpath "${BIT:-$(cd "$(dirname "$0")/.." && pwd)/dist/git}"); T=$(cd "$(dirname "$0")" && pwd)
R=${GIT:-/opt/git-2.47.3/bin/git}; O=$BIT; export BLOOD_GIT_ORIGINAL=$R GIT_CONFIG_NOSYSTEM=1 GIT_AUTHOR_NAME=a GIT_AUTHOR_EMAIL=a@b GIT_COMMITTER_NAME=a GIT_COMMITTER_EMAIL=a@b
d=$(mktemp -d ${1:-/dev/shm}/speed-XXXX); export HOME=$d; cd $d; $R init -q -b main r; cd r; $R config gc.auto 0; $R config maintenance.auto false
python3 -I - <<'P'
import os, random
r = random.Random(1)
for i in range(400):
    os.makedirs(f'src/part{i % 20}/d{i}')
    for j in range(50): open(f'src/part{i % 20}/d{i}/file-name-{j}.ts', 'w').write(f'// {i} {j}\n' + ''.join(f'const v{r.randrange(9**6)} = {r.random()};\n' for _ in range(r.randrange(5, 90))))
P
$R add -A; $R commit -qm one; $R repack -adq; $R checkout -q -b few; for i in $(seq 0 7 399); do echo "// few" >>src/part$((i % 20))/d$i/file-name-3.ts; done; $R commit -qam few
$R checkout -q -b many; find src -name 'file-name-[0-9].ts' | xargs sed -i '1s/$/ many/'; $R commit -qam many; $R checkout -q --orphan none; $R rm -rfq .; echo x >x; $R add x; $R commit -qm none; $R checkout -q main; sleep 1.1; $R status >/dev/null
f=src/part3/d3/file-name-1.ts; front="-C $d/r -c core.fsmonitor=false -c sparse.expectFilesOutsideOfPatterns=false -c core.fsync=objects,reference -c core.fsyncMethod=fsync"
cat >$d/point <<P
export GIT_INDEX_FILE=$d/point-index; cp .git/index \$GIT_INDEX_FILE; g="\$1 $front"
\$g read-tree --reset HEAD && \$g add -A -- . && c=\$(\$g commit-tree \$(\$g write-tree) -m saved) && \$g update-ref refs/saves/point \$c
P
time_(){ n=$1 runs=$2 prep=$3 cmd=$4; line="$n:"; for g in $R $O; do line="$line $(hyperfine -N -w 2 -r $runs -p "$(echo "$prep" | sed "s#GIT#$R#g")" "$(echo "$cmd" | sed "s#GIT#$g#g")" --export-json $d/j >/dev/null 2>$d/e && python3 -I -c 'import json,sys; r=json.load(open(sys.argv[1]))["results"][0]; print("%.1f ms (cpu %.0f)" % (r["median"]*1000, (r["user"]+r["system"])*1000))' $d/j || head -c 200 $d/e)"; done; echo "$line"; }
time_ "commit -qam, one file" 12 "sh -c 'echo \$\$ >>$f'" "GIT commit -qam x"
time_ "commit -qm, one file staged" 12 "sh -c 'echo \$\$ >>$f; GIT add $f'" "GIT commit -qm x"
$R reset -q --hard; $R tag -f start >/dev/null
time_ "checkout, 58 files differ" 12 "GIT checkout -q start" "GIT checkout -q few"
time_ "switch, 4,000 files differ" 8 "GIT checkout -q start" "GIT switch -q many"
time_ "checkout, 20,000 new files" 4 "GIT checkout -q none" "GIT checkout -q few"
$R checkout -q few; time_ "checkout -b NAME" 12 "sh -c 'GIT checkout -q few; GIT branch -qD new 2>/dev/null; true'" "GIT checkout -q -b new"
$R checkout -q few; time_ "restore one file" 12 "sh -c 'echo \$\$ >>$f'" "GIT restore $f"
time_ "checkpoint, one file changed" 10 "sh -c 'echo \$\$ >>$f'" "sh $d/point GIT"
cd /; rm -rf "${d:?}"
