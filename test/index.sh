#!/bin/bash
# real git's indexes through our reader and writer must come back byte for byte
BIT=$(realpath "${BIT:-$(cd "$(dirname "$0")/.." && pwd)/dist/git}"); T=$(cd "$(dirname "$0")" && pwd)
R=${GIT:-/opt/git-2.47.3/bin/git}; O=$BIT; export BLOOD_GIT_ORIGINAL=/bin/false GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_AUTHOR_NAME=a GIT_AUTHOR_EMAIL=a@b GIT_COMMITTER_NAME=a GIT_COMMITTER_EMAIL=a@b
d=$(mktemp -d /dev/shm/index.XXXX); n=0; bad=0
rt(){ n=$((n+1)); $O blood-index-roundtrip .git/index $h >$d/out 2>$d/err; rc=$?; cmp -s .git/index $d/out || { bad=$((bad+1)); echo "DIFF $h v$v $1 rc=$rc $(head -c 200 $d/err) $(stat -c%s .git/index $d/out | xargs)"; cmp .git/index $d/out | head -1; }; }
for h in sha1 sha256; do for v in 2 3 4; do
  cd $d; rm -rf r; $R init -q --object-format=$h r; cd r; $R update-index --index-version $v; rt empty
  mkdir -p a/b/c d; for i in $(seq 60); do echo $i >a/b/f$i; echo $i >a/b/c/g$i; echo $i >d/h$i; done; long=$(printf 'x%.0s' $(seq 200)); mkdir -p $long/$long; echo l >$long/$long/$long; printf 'z' >$'caf\xc3\xa9 \t\xff'; ln -s d lnk; echo x >run; chmod +x run
  $R add -A; rt added; $R commit -qm one; rt committed; $R write-tree >/dev/null; rt tree
  echo more >>a/b/f1; $R add a/b/f1; rt stale-tree
  echo n >new; $R add -N new; rt intent; $R update-index --skip-worktree d/h1; rt skip; $R update-index --assume-unchanged d/h2; rt assume; $R reset -q; $R update-index --no-skip-worktree d/h1 --no-assume-unchanged d/h2
  $R checkout -q -b side; echo side >d/h3; $R commit -qam side; $R checkout -q -; echo main >d/h3; $R commit -qam main; $R merge side >/dev/null; rt conflict; echo ok >d/h3; $R add d/h3; rt resolve-undo; $R commit -qm m
  $R update-index --untracked-cache 2>/dev/null; $R status >/dev/null; rt untracked-cache
done; done
h=sha1; v=2; cd $d; rm -rf r; $R init -q r; cd r; mkdir $(seq -f 'd%g' 200); for i in $(seq 200); do for j in $(seq 100); do echo $i.$j >d$i/some-file-name-$j.ts; done; done; $R add -A; $R commit -qm big; rt big20000
$R update-index --split-index; $O blood-index-roundtrip .git/index sha1 >/dev/null 2>&1; echo "split index exit (want 3): $?"; $R update-index --no-split-index
# damaged input must be refused, never trap (101)
python3 -I - "$O" .git/index $d <<'P'
import subprocess,sys,random,hashlib,collections
o,src,d=sys.argv[1:]; b=open(src,'rb').read()[:0]; random.seed(7); full=open(src,'rb').read()
import struct
small=subprocess.run([os.environ.get('GIT', '/opt/git-2.47.3/bin/git'),'init','-q',d+'/s']); 
for i in range(12): open(f'{d}/s/n{i}','w').write(str(i))
import os; os.makedirs(d+'/s/k/l'); open(d+'/s/k/l/m','w').write('m')
g=lambda *a: subprocess.run([os.environ.get('GIT', '/opt/git-2.47.3/bin/git'),'-C',d+'/s',*a],check=True,capture_output=True)
g('add','-A'); g('commit','-qm','x'); base={2:open(d+'/s/.git/index','rb').read()}
g('update-index','--index-version','4'); base[4]=open(d+'/s/.git/index','rb').read()
c=collections.Counter()
for k in range(1500):
    x=bytearray(random.choice([base[2],base[4]]))
    for _ in range(random.randint(1,4)):
        m=random.random()
        if m<.7: x[random.randrange(len(x)-20)]=random.choice([0,1,127,128,255,random.randrange(256)])
        elif m<.85: q=random.randrange(12,len(x)-20); del x[q:min(q+random.randint(1,30),len(x)-20)]
        else: q=random.randrange(12,len(x)-20); x[q:q]=bytes(random.randrange(256) for _ in range(random.randint(1,20)))
    if random.random()<.95: x[-20:]=hashlib.sha1(x[:-20]).digest()
    open(d+'/f','wb').write(x); r=subprocess.run([o,'blood-index-roundtrip',d+'/f','sha1'],capture_output=True); c[r.returncode]+=1
    if r.returncode not in (0,2,3): print('CRASH',k,r.returncode,r.stderr[:300]); open(d+'/crash','wb').write(x); break
print('damaged inputs by exit code:',dict(c))
P
echo "$n indexes, $bad differ"; hyperfine -N -w 5 -r 60 "$O blood-index-roundtrip .git/index sha1" 2>/dev/null | grep -E 'Time|Range'; rm -rf $d
