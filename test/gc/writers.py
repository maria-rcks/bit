# gc again and again while eight real gits commit new files in worktrees of their own. No run may fail or go to the original, and every commit has to be whole. Args: seconds [options for gc, or -cgc.NAME=VALUE...]. BIT names the program.
# CMD='repack -ad' runs another command in place of gc.
# With `--prune=now` git itself loses what others are writing, and so may ours. Everything else has to survive.
import os, subprocess, sys, tempfile, threading, time
G = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + '/dist/git'); CMD = os.environ.get('CMD', 'gc --quiet').split(); secs = float(sys.argv[1]); MORE = sys.argv[2:]; T = tempfile.mkdtemp(prefix='writers', dir='/dev/shm'); R = T + '/r'; os.mkdir(R); os.mkdir(T + '/home')
open(T + '/orig', 'w').write('#!/bin/sh\necho "$1" >> %s/handed\nexec %s "$@"\n' % (T, G)); os.chmod(T + '/orig', 0o755)
env = dict(PATH='/usr/bin:/bin', HOME=T + '/home', BLOOD_GIT_ORIGINAL=T + '/orig', GIT_AUTHOR_NAME='a', GIT_AUTHOR_EMAIL='a@b', GIT_COMMITTER_NAME='a', GIT_COMMITTER_EMAIL='a@b')
def run(d, *a, p=G): return subprocess.run([p, *[y for x in a for y in (['-c', x[2:]] if x.startswith('-cgc.') else [x])]], cwd=d, env=env, capture_output=True, text=True)
def g(d, *a): r = run(d, *a); assert r.returncode == 0, (a, r.stderr); return r.stdout.strip()
g(R, 'init', '-q', '-b', 'main'); g(R, 'config', 'gc.auto', '0'); g(R, 'config', 'maintenance.auto', 'false')
for i in range(300): os.makedirs(R + '/d%d' % (i % 20), exist_ok=True); open(R + '/d%d/f%d' % (i % 20, i), 'w').write('%d\n' % i)
g(R, 'add', '-A'); g(R, 'commit', '-qm', 'one'); W = [T + '/w%d' % i for i in range(8)]
for i, w in enumerate(W): g(R, 'worktree', 'add', '-q', '-b', 'b%d' % i, w)
# A commit is stored first and named last. What a `gc` in between has put into a pack, `repack -a -d` may only throw away once it is an hour old.
def named_late(age):
    d = T + '/late%d' % age; os.mkdir(d); g(d, 'init', '-q', '-b', 'main'); open(d + '/f', 'w').write('1'); g(d, 'add', 'f'); g(d, 'commit', '-qm', '1'); before = {os.path.join(a, x) for a, _, fs in os.walk(d + '/.git/objects') for x in fs}
    open(d + '/f', 'w').write('mine %d' % age); g(d, 'add', 'f'); c = g(d, 'commit-tree', '-p', 'HEAD', '-m', 'late', g(d, 'write-tree')); g(d, 'reset', '-q', '--hard'); t = time.time() - age
    for a, _, fs in os.walk(d + '/.git/objects'): [os.utime(os.path.join(a, x), (t, t)) for x in fs if os.path.join(a, x) not in before]
    for words in (['gc', '--quiet'], ['repack', '-a', '-d', '-q']): r = run(d, *words, p=O); assert r.returncode == 0, (words, r.stderr)
    return run(d, 'cat-file', '-e', c + '^{tree}').returncode == 0 and run(d, 'update-ref', 'refs/heads/late', c).returncode == 0 and run(d, 'fsck', '--full').returncode == 0
late = [named_late(0), named_late(7200), named_late(-86400)]
stop = time.time() + secs; made = [[] for _ in W]; bad = []; hurt = []
def write(i):
    n = 0
    while time.time() < stop:
        n += 1
        for k in range(3): open(W[i] + '/d%d/new%d-%d' % ((n + k) % 20, n, k), 'w').write('%d %d %d\n' % (i, n, k))
        r = run(W[i], 'add', '-A')
        if r.returncode == 0: r = run(W[i], 'commit', '-qm', 'n%d' % n)
        if r.returncode: hurt.append(r.stderr[:120]); continue
        made[i].append(g(W[i], 'rev-parse', 'HEAD'))
def refs(i):
    # Branches come and go without a pause, each deletion with the lock of `packed-refs`.
    n = 0
    while time.time() < stop:
        n += 1; x = run(R, 'update-ref', 'refs/heads/t%d/x%d' % (i, n % 5), 'main'); y = run(R, 'update-ref', '-d', 'refs/heads/t%d/x%d' % (i, n % 5)); [hurt.append(z.stderr[:120]) for z in (x, y) if z.returncode and 'File exists' not in z.stderr]
ts = [threading.Thread(target=write, args=(i,)) for i in range(8)] + [threading.Thread(target=refs, args=(i,)) for i in range(int(os.environ.get('REFS', 6)))]; [t.start() for t in ts]; runs = 0
while time.time() < stop:
    words = [*[x for x in MORE if x.startswith('-c')], *CMD, *[x for x in MORE if not x.startswith('-c')]]; r = run(R, *words, p=O); runs += 1
    if r.returncode: bad.append((words, r.returncode, r.stderr[-200:]))
[t.join() for t in ts]; handed = open(T + '/handed').read().split() if os.path.exists(T + '/handed') else []
heads = [m[-1] for m in made if m]; lost = [c for m in made for c in m if run(R, 'cat-file', '-e', c + '^{tree}').returncode]; f = run(R, 'fsck', '--full', '--no-dangling')
print('writers:', runs, 'runs beside', sum(map(len, made)), 'commits;', len(bad), 'failed,', handed.count(CMD[0]), 'handed over,', len(lost), 'commits lost, fsck %d,' % f.returncode, len(hurt), 'commands of the others failed', hurt[:1], bad[:2], f.stderr[-300:] if f.returncode else '')
print('named late:', 'kept' if late[0] else 'LOST', '| unused for two hours:', 'KEPT' if late[1] else 'gone', '| from tomorrow:', 'kept' if late[2] else 'LOST')
