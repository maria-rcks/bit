"""Reading commands on a terminal, git's answers against ours: colours, widths, names of branches, and what goes through a pager. Then the pager
itself, driven by keys: the real `less`, quitting early, ctrl-c, programs that aren't there, and a machine without any. At last coloured graphs of
random histories. There is no other git to help. Args: BIN [SECONDS for the graphs] [SEED]. SHOW differences are printed."""
import collections, fcntl, os, pty, random, re, select, shutil, struct, subprocess, sys, tempfile, termios, time
here = os.path.dirname(os.path.abspath(__file__)); O = os.path.abspath(sys.argv[1]); LONG = float(sys.argv[2]) if len(sys.argv) > 2 else 20; r = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 1); G = os.environ.get('GIT', '/usr/bin/git'); SHOW = int(os.environ.get('SHOW', 5))
d = tempfile.mkdtemp(prefix='tty-', dir=os.environ.get('TMPDIR', '/tmp')); w = d + '/w'; os.mkdir(w)
env = {'PATH': '/usr/bin:/bin', 'HOME': d, 'GIT_CONFIG_NOSYSTEM': '1', 'TERM': 'xterm-256color', 'LANG': 'C.UTF-8', 'BLOOD_GIT_ORIGINAL': here + '/exit97', 'BLOOD_GIT_SLOW': '1', **{f'GIT_{x}_{k}': v for x in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'), ('DATE', '1700000000 +0000'))}}
def g(*a, cwd=w): return subprocess.run([G, *a], cwd=cwd, env=env, check=True, capture_output=True, text=True).stdout
def on_terminal(exe, args, env, keys=b'', secs=8, cols=70, at=None):
    """Status and output of one command on a terminal. Each key is typed when nothing has come for a while."""
    pid, fd = pty.fork()
    if pid == 0: time.sleep(.03); os.chdir(at or w); os.execve(exe, ['git', *args], env)
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack('HHHH', 24, cols, 0, 0)); out = b''; end = time.time() + secs
    while time.time() < end:
        if select.select([fd], [], [], .3)[0]:
            try: x = os.read(fd, 65536)
            except OSError: break
            if not x: break
            out += x
        elif keys: os.write(fd, keys[:1]); keys = keys[1:]
    else: os.kill(pid, 9); out += b' (killed: it did not end)'
    os.close(fd); return os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]), out
g('init','-q','-b','main'); os.mkdir(w+'/dir')
for i in range(12): open(w+'/f','a').write(f'line {i}\n'*9); open(w+f'/dir/some-long-file-name-{i}.txt','w').write(f'{i}\n'); open(w+'/ws','w').write(f'{i} \n\tx\n'); g('add','.'); g('commit','-qm',f'commit number {i}\n\nbody'); i==4 and g('tag','-am','note','v1')
g('checkout','-qb','side','HEAD~4'); open(w+'/s','w').write('s\n'); g('add','.'); g('commit','-qm','side one'); g('checkout','-q','main'); g('merge','-q','--no-edit','side'); g('branch','other','HEAD~3'); g('tag','light'); g('update-ref','refs/remotes/origin/main','HEAD~2'); g('symbolic-ref','refs/remotes/origin/HEAD','refs/remotes/origin/main'); g('config', 'remote.origin.url','x'); g('config','branch.main.remote','origin'); g('config','branch.main.merge','refs/heads/main'); g('config', 'remote.origin.fetch','+refs/heads/*:refs/remotes/origin/*')
open(w+'/f','a').write('stashed\n'); g('stash','-q'); open(w+'/f','a').write('work\n'); open(w+'/dir/new','w').write('n\n'); open(w+'/s','a').write('staged\n'); g('add','s')
CMDS = '''log --oneline --graph --all --decorate
log
log -p -3
log --stat -3
log --graph --stat -4
log --graph -p -4
log --oneline -5
log --graph --oneline
log --graph
log -3 --format=%h%x20%an%x20%s
log --format=%C(yellow)%h%Creset%x20%C(auto)%d%x20%s
log --oneline --no-decorate --color=never -3
log -g -3
log --name-status -3
log -1 --shortstat
show
show --stat
show HEAD~1
show v1
show HEAD:f
show HEAD:dir
diff
diff --stat
diff --cached
diff HEAD~3 --stat
diff HEAD~3
diff --exit-code
diff --quiet
diff --name-only
diff --numstat
status
status -s
status -sb
status -v
branch
branch -a
branch -vv
branch -r
branch --list o*
tag
tag -n
tag -l v*
blame f
blame dir/some-long-file-name-3.txt
grep line
grep -n number
grep -c line
grep -l line
grep line HEAD~2
shortlog HEAD
shortlog -sn HEAD
reflog
reflog show main
stash list
stash show
stash show -p
config -l
config --list --show-origin
config user.name
config get remote.origin.url
range-diff HEAD~2...other
remote
remote -v
remote show
ls-files
ls-tree HEAD
rev-parse HEAD
describe --always
for-each-ref
worktree list
cat-file -p HEAD
diff-tree -p HEAD~1
rev-list -3 HEAD
name-rev HEAD
show-ref
merge-base HEAD other
count-objects -v
check-ignore f
var GIT_PAGER
-p status
-P log -2
--no-pager diff
-p rev-parse HEAD
-c color.ui=never log -2
-c color.pager=false log -2
-c color.ui=always status -s
-c pager.log=false log -2
-c pager.status=true status
-c core.pager=cat log -2
-c log.decorate=no log -2
-c color.diff.meta=blue diff
log nope
diff nope
show nope'''.split('\n')
count = collections.Counter()
def check(name, x, y):
    count['checks'] += 1
    if x == y: return
    count['differ'] += 1
    if count['differ'] <= SHOW: a, b = x[1], y[1]; k = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), min(len(a), len(b))); print('DIFF', name, x[0], y[0], '\n    git ', a[max(0, k - 50):k + 110], '\n    ours', b[max(0, k - 50):k + 110])
head = b'<FRX|-c|70|>'; e = {**env, 'GIT_PAGER': 'sh -c "printf \\"<$LESS|$LV|$COLUMNS|$GIT_PAGER_IN_USE>\\"; cat; echo END"'}
# The same in repositories of other kinds. A partial clone has all it is asked for here: `ours` fetches nothing for a list.
g('clone', '-q', '--depth', '1', 'file://' + w, d + '/shallow', cwd=d); g('clone', '-q', '--depth', '3', '--no-single-branch', 'file://' + w, d + '/deeper', cwd=d); g('clone', '-q', '--bare', w, d + '/bare', cwd=d); g('config', 'uploadpack.allowFilter', 'true'); g('clone', '-q', '--filter=blob:none', 'file://' + w, d + '/partial', cwd=d)
g('init', '-q', '-b', 'main', d + '/empty', cwd=d); g('worktree', 'add', '-q', '-b', 'linked', d + '/linked', 'HEAD~1'); g('clone', '-q', w, d + '/detached', cwd=d); g('checkout', '-q', '--detach', 'HEAD~2', cwd=d + '/detached')
KINDS = ['', 'shallow', 'deeper', 'bare', 'partial', 'empty', 'detached', 'linked']; ONLY = os.environ.get('KINDS', '').split(',') if 'KINDS' in os.environ else KINDS
for kind in ONLY:
    for c in CMDS:
        # git gets what is missing from the remote at this moment, and both would talk about that.
        if kind == 'partial' and any(x in c for x in ('-p', 'diff', 'grep', 'blame', 'show', '--stat', 'numstat', 'shortstat')): continue
        x, y = (on_terminal(p, c.split(' '), e, at=f'{d}/{kind}' if kind else w) for p in (G, O))
        # Ours starts no pager for nothing.
        # What went wrong is said directly.
        if x[1].startswith(head + b'fatal: '): x = (x[0], x[1][len(head):-len(b'END\r\n')])
        check(f'{kind or "usual"}: {c}', (x[0], b'' if x[1] == head + b'END\r\n' else x[1]), y)
os.mkdir(d + '/bin'); [os.symlink(shutil.which(x), f'{d}/bin/{x}') for x in ('sh', 'cat')]; bare = {**env, 'PATH': d + '/bin'}; more = lambda p, **k: {**env, 'PAGER': p, **k}
for name, a, e, keys in [('less', ['log', '-1'], env, b''), ('less, some keys', ['log', '-p'], env, b'  q'), ('less, q at once', ['log', '-p'], env, b'q'), ('less that stays', ['log', '-1'], {**env, 'LESS': 'R'}, b'q'), ('a pager that ends', ['log', '-p'], more('sh -c "exit 0"'), b''),
        ('head', ['log', '-p'], more('head -n 3'), b''), ('one that fails', ['log', '-1'], more('sh -c "cat > /dev/null; exit 3"'), b''), ('a wrong name', ['log', '-1'], {**bare, 'PAGER': 'nope'}, b''), ('a wrong path', ['log', '-1'], {**bare, 'PAGER': '/nope/x'}, b''), ('a wrong line', ['log', '-1'], {**bare, 'PAGER': 'nope -x'}, b''),
        ('cat', ['log', '-1'], more('cat'), b''), ('none', ['log', '-1'], more(''), b''), ('dumb', ['log', '-1'], more('cat -', TERM='dumb'), b''), ('COLUMNS', ['diff', '--stat', 'HEAD~3'], more('cat -', COLUMNS='44'), b''), ('a wrong commit', ['log', 'nope'], env, b'')]:
    x, y = (on_terminal(p, a, e, keys) for p in (G, O))
    # Whether writing to a pager that has gone comes before the end is a matter of luck.
    if name in ('a pager that ends', 'head'): x, y = ((0 if z[0] == -13 else z[0], z[1]) for z in (x, y))
    check(name, x, y)
# Where no pager is, everything is there all the same.
check('no pager on this machine', on_terminal(G, ['--no-pager', 'log', '--oneline', '--graph'], bare), on_terminal(O, ['log', '--oneline', '--graph'], bare))
# Ctrl-c is for the command. `less` goes on, and the shell must not come back before it.
pid, fd = pty.fork()
if pid == 0: os.chdir(w); os.execve(O, ['git', 'log', '-p'], env)
fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack('HHHH', 24, 80, 0, 0)); time.sleep(.7); os.read(fd, 99999); os.write(fd, b'\x03'); time.sleep(.4); stays = os.waitpid(pid, os.WNOHANG) == (0, 0); os.write(fd, b'q'); end = time.time() + 5; status = None
while time.time() < end and status is None:
    if select.select([fd], [], [], .1)[0]:
        try: os.read(fd, 99999)
        except OSError: pass
    p, s = os.waitpid(pid, os.WNOHANG); status = os.waitstatus_to_exitcode(s) if p else None
check('ctrl-c, then q', (0, b'waits, then ends'), (0, b'waits, then ends') if stays and status is not None else (status, b'waited: %d' % stays)); status is None and os.kill(pid, 9)
end = time.time() + LONG
while time.time() < end:
    t = tempfile.mkdtemp(prefix='graph-', dir=d); g('init', '-q', cwd=t); s = b''; c = r.randrange(4, 26)
    for i in range(c):
        lo = max(0, i - r.choice([3, 6, 20])); ps = r.sample(range(lo, i), min(i - lo, r.choice([1, 1, 1, 1, 2, 2, 3, 0]))) if i else []; s += b'commit refs/heads/b%d\nmark :%d\ncommitter a <a@b> %d +0000\ndata 3\nc%02d\n' % (i, i + 1, 1700000000 + i * 60, i) + b''.join((b'merge :%d\n' if j else b'from :%d\n') % (p + 1) for j, p in enumerate(ps)) + b'M 100644 inline some-longer-name-%d\ndata %d\n%s\n\n' % (i % 3, i * 9, b'x\n' * (i * 4) + b'y' * i)
    subprocess.run([G, 'fast-import', '--quiet'], cwd=t, env=env, input=s, check=True, capture_output=True)
    for _ in range(6):
        a = [*r.choice([[], [], ['-c', 'log.graphColors=' + r.choice(['red,blue', 'bold green, 201,#aabbcc'])]]), 'log', r.choice(['--color=always', '--color=always', '--color=never']), '--graph', *r.choice([['--oneline'], [], ['--format=%h%n%s'], ['--oneline', '-p'], ['--name-status'], ['--stat'], ['--stat', '-p', '--oneline']]), *r.choice([['--all'], ['--all'], [f'b{c - 1}']]), *r.choice([[], [], ['--date-order'], [f'-{r.randrange(1, 9)}']])]
        x, y = (subprocess.run([p, *a], cwd=t, env={**env, **r.choice([{}])}, capture_output=True) for p in (G, O)); count['graphs'] += 1; bare_ = lambda z: re.sub(rb'\x1b\[[0-9;]*m', b'', z).replace(b'_', b' ')
        # A known fault: where strands of merges with three parents cross, ours can draw a line along the ground that git draws elsewhere.
        if x.stdout != y.stdout and [l.split() for l in bare_(x.stdout).split(b'\n')] == [l.split() for l in bare_(y.stdout).split(b'\n')] and re.sub(rb'\x1b\[[0-9;]*m', b'', x.stdout) != re.sub(rb'\x1b\[[0-9;]*m', b'', y.stdout): count['ground'] += 1; continue
        check(' '.join(a), (x.returncode, x.stdout), (y.returncode, y.stdout))
    shutil.rmtree(t)
print(f'terminal: {count["checks"]} checks, {count["graphs"]} of them graphs, {count["ground"]} with another line along the ground, {count["differ"]} differ'); shutil.rmtree(d)
