# The same random repository, real `git gc` on one copy and ours on the other. Compares objects, cruft, reflogs and refs. Args: seed seconds
import os, random, shutil, subprocess, sys, tempfile, time
seed, secs = int(sys.argv[1]), float(sys.argv[2]); r = random.Random(seed)
G = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + '/dist/git'); now = int(time.time()); DAY = 86400
d = tempfile.mkdtemp(prefix='gcdiff', dir='/dev/shm'); H = d + '/home'; os.mkdir(H)
env = dict(PATH='/usr/bin:/bin', HOME=H, GIT_AUTHOR_NAME='a', GIT_AUTHOR_EMAIL='a@example.com', GIT_COMMITTER_NAME='a', GIT_COMMITTER_EMAIL='a@example.com')
def run(prog, *a, cwd, when=None, inp=None, extra={}):
    e = dict(env, **extra)
    if when: e['GIT_COMMITTER_DATE'] = e['GIT_AUTHOR_DATE'] = '%d +0000' % when
    return subprocess.run([prog, *a], cwd=cwd, env=e, capture_output=True, input=inp)
def git(*a, cwd, when=None, inp=None):
    p = run(G, *a, cwd=cwd, when=when, inp=inp)
    if p.returncode: raise SystemExit('git %s: %s' % (a, p.stderr[-300:]))
    return p.stdout.decode().strip()
def build(R):
    git('init', '-q', '-b', 'main', R, cwd=d); git('config', 'gc.auto', '0', cwd=R); t = now - r.choice([200, 100, 40, 5]) * DAY; trees = [R]
    def commit(w):
        nonlocal t
        t = min(now - 5, t + r.randrange(1, 9) * DAY); os.makedirs(w + '/dir', exist_ok=True)
        for _ in range(r.randrange(1, 4)): open(w + r.choice(['/a', '/b', '/dir/c', '/dir/d%d' % r.randrange(5)]), 'a').write('%d\n' % r.getrandbits(60) * r.randrange(1, 40))
        git('add', '-A', cwd=w); git('commit', '-q', '-m', 'm', cwd=w, when=t)
    commit(R)
    for k in range(r.randrange(8, 30)):
        w = r.choice(trees); x = r.randrange(11)
        if x < 5: commit(w)
        elif x == 5: git('reset', '-q', '--hard', 'HEAD~1' if run(G, 'rev-parse', '-q', '--verify', 'HEAD~1', cwd=w).returncode == 0 else 'HEAD', cwd=w, when=t)
        elif x == 6: git('checkout', '-q', '-b', 'b%d' % k, cwd=w, when=t)
        elif x == 7: git('tag', '-a', '-m', 't', 't%d' % k, cwd=w, when=t)
        elif x == 8 and len(trees) < 4: p = '%s-w%d' % (R, k); git('worktree', 'add', '-q', '-b', 'w%d' % k, p, cwd=R, when=t); trees.append(p)
        elif x == 9: git('repack', '-q', *(['-d'] if r.random() < .5 else ['-a', '-d', '--cruft'] if r.random() < .5 else []), cwd=R)
        else:
            open(w + '/s', 'w').write('stash %d\n' % r.getrandbits(50)); git('add', 's', cwd=w); git('stash', '-q', cwd=w, when=t)
        if r.random() < .15: git('pack-refs', '--all', *(['--prune'] if r.random() < .7 else ['--no-prune']), cwd=R)
        for q in range(r.randrange(3)): git('hash-object', '-w', '--stdin', cwd=R, inp=b'loose %d' % r.getrandbits(50))
    if len(trees) > 1 and r.random() < .5:                         # an abandoned worktree, new or old, sometimes locked
        w = trees.pop(); r.random() < .3 and git('worktree', 'lock', w, cwd=R); shutil.rmtree(w); ix = [R + '/.git/worktrees/' + x + '/index' for x in os.listdir(R + '/.git/worktrees')]; r.random() < .6 and [os.utime(x, (now - 200 * DAY,) * 2) for x in ix if os.path.exists(x)]
    for h in [R + '/.git/HEAD'] + [R + '/.git/worktrees/' + x + '/HEAD' for x in (os.listdir(R + '/.git/worktrees') if os.path.isdir(R + '/.git/worktrees') else [])]:
        t = open(h).read()
        if t.startswith('ref: ') and r.random() < .15: os.unlink(h); os.symlink(t[5:].strip(), h)
    open(trees[-1] + '/staged', 'w').write('staged %d' % seed); git('add', 'staged', cwd=trees[-1])
    for root, _, files in os.walk(R + '/.git/objects'):            # ages: some old enough to drop
        for f in files:
            if r.random() < .6: a = now - r.choice([1, 13, 15, 60]) * DAY + r.choice([-300, 300]); os.utime(os.path.join(root, f), (a, a))
    if r.random() < float(os.environ.get('LENT', .2)):             # another folder lends some or all of it, and may have a copy of what is here
        far = os.path.dirname(R) + '/lender/objects'; own = R + '/.git/objects'; os.makedirs(far + '/pack'); share = r.choice([1, .5, .2]); put = lambda a, b: shutil.copy2(a, b) if r.random() < .3 else os.rename(a, b)
        for x in os.listdir(own):
            if len(x) == 2:
                for f in os.listdir(own + '/' + x):
                    if r.random() < share: os.makedirs(far + '/' + x, exist_ok=True); put('%s/%s/%s' % (own, x, f), '%s/%s/%s' % (far, x, f))
        for p in {x.rsplit('.', 1)[0] for x in os.listdir(own + '/pack')}:
            if r.random() < share: move = r.random() < .3; [shutil.copy2(own + '/pack/' + x, far + '/pack/' + x) if move else os.rename(own + '/pack/' + x, far + '/pack/' + x) for x in os.listdir(own + '/pack') if x.startswith(p + '.')]
        os.makedirs(own + '/info', exist_ok=True); open(own + '/info/alternates', 'w').write(far + '\n')
def state(R):
    s = {}; pd = R + '/.git/objects/pack'; os.makedirs(pd, exist_ok=True)
    s['lender'] = sorted((os.path.join(a, f), os.stat(os.path.join(a, f)).st_mtime_ns, open(os.path.join(a, f), 'rb').read()) for a, _, fs in os.walk(os.path.dirname(R) + '/lender') for f in fs)
    for f in sorted(os.listdir(pd)):
        if not f.endswith('.idx'): continue
        kind = 'cruft' if os.path.exists(pd + '/' + f[:-4] + '.mtimes') else 'pack'
        if run(G, 'verify-pack', pd + '/' + f, cwd=R).returncode: s['bad pack'] = f
        s.setdefault(kind, set()).update(l.split()[1] for l in open(pd + '/' + f, 'rb') and run(G, 'show-index', cwd=R, inp=open(pd + '/' + f, 'rb').read()).stdout.splitlines())
        if kind == 'cruft':
            n = len(s['cruft']); m = open(pd + '/' + f[:-4] + '.mtimes', 'rb').read(); s['mtimes'] = [int.from_bytes(m[12 + 4 * i:16 + 4 * i], 'big') for i in range(n)]
    s['packs named'] = sorted(open(R + '/.git/objects/info/packs').read().split()[1::2]) == sorted(x for x in os.listdir(pd) if x.endswith('.pack')); s['loose'] = set((a + b).encode() for a in os.listdir(R + '/.git/objects') if len(a) == 2 for b in os.listdir(R + '/.git/objects/' + a))
    s['dirs'] = sorted(a for a in os.listdir(R + '/.git/objects') if os.listdir(R + '/.git/objects/' + a))   # ours leaves the empty folders
    for root, _, files in os.walk(R + '/.git'):
        for f in files:
            p = os.path.relpath(os.path.join(root, f), R + '/.git')
            if '/logs/' in '/' + p or p.startswith('refs/') or p == 'info/refs' or f in ('packed-refs', 'HEAD', 'index') or f.endswith('.lock') or f.startswith('tmp_') or f == 'gc.pid': s[p] = open(os.path.join(root, f), 'rb').read() if not os.path.islink(os.path.join(root, f)) else b'link ' + os.readlink(os.path.join(root, f)).encode(); s[p] = s[p].replace(b' +0000\n', b' +0000\t\n') if 'logs/' in p else s[p]
    f = run(G, 'fsck', '--full', cwd=R); s['deep'] = max([int(x.split()[3].rstrip(':')) for y in os.listdir(pd) if y.endswith('.idx') for x in run(G, 'verify-pack', '-v', pd + '/' + y, cwd=R).stdout.decode().splitlines() if x.startswith('chain length')] or [0]); s['fsck'] = (f.returncode, [l for l in f.stderr.splitlines() if b'dangling' not in l and b'notice' not in l])
    return s
SPY = d + '/spy'; USED = d + '/used'; open(SPY, 'w').write('#!/bin/sh\necho "$*" >> %s\nexec %s "$@"\n' % (USED, G)); os.chmod(SPY, 0o755)
n = 0; t0 = time.time(); bad = []; packs = drops = logs = crufts = 0
while time.time() - t0 < secs and not bad:
    n += 1; W = d + '/w'; shutil.rmtree(W, ignore_errors=True); os.mkdir(W); build(W + '/r')
    A, B = d + '/A', d + '/B'
    for x in (A, B): shutil.rmtree(x, ignore_errors=True)
    before = set(l.split()[0] for l in run(G, 'cat-file', '--batch-all-objects', '--batch-check', cwd=W + '/r').stdout.split(b'\n') if l)
    os.rename(W, A); st = {}
    def use(P):                                                   # both runs see the same paths
        os.rename(P, W)
    shutil.copytree(A, B, symlinks=True)
    oldlogs = None; how = r.choice([['gc']] * 4 + [['maintenance', 'run'], ['maintenance', 'run', '--task=gc'], ['maintenance', 'run', '--no-quiet'], ['-c', 'pack.window=3', '-c', 'pack.depth=2', '-c', 'core.compression=1', 'gc'], ['-c', 'pack.threads=2', '-c', 'gc.packRefs=true', '-c', 'gc.logExpiry=2.days', '-c', 'gc.worktreePruneExpire=now', 'gc'], ['gc', '--prune=now'], ['gc', '--no-prune'], ['gc', '--prune=30.days.ago'], ['-c', 'gc.pruneExpire=3.days', 'gc'], ['-c', 'gc.reflogExpire=60.days.ago', '-c', 'gc.reflogExpireUnreachable=now', 'gc', '--quiet'], ['-c', 'gc.reflogExpire=never', '-c', 'gc.reflogExpireUnreachable=never', 'gc'], ['-c', 'gc.pruneExpire=never', '-c', 'gc.reflogExpire=now', 'gc']])
    for P, prog in ((A, G), (B, O)):
        use(P); 
        if oldlogs is None: oldlogs = sum(len(open(os.path.join(a, f), 'rb').read()) for a, _, fs in os.walk(W + '/r/.git/logs') for f in fs)
        p = run(prog, *how, cwd=W + '/r', extra={'BLOOD_GIT_ORIGINAL': SPY}); s = state(W + '/r'); s['rc'] = p.returncode; s['out'] = p.stdout; s['err'] = p.stderr; st[prog] = s; os.rename(W, P)
    a, b = st[G], st[O]
    if a['lender']:                                                 # what the lender has as a file too, git leaves as it is or drops, and ours packs it
        spare = {(os.path.basename(os.path.dirname(p)) + os.path.basename(p)).encode() for p, _, _ in a['lender'] if len(os.path.basename(p)) == 38}
        for x in (a, b): x['own'] = set().union(*(x.pop(k, set()) for k in ('pack', 'cruft', 'loose'))); x.pop('dirs'); x.pop('mtimes', 0); x.pop('out')
        b['own'] -= spare - a['own']
    if 'pack.depth=2' in how and b['deep'] > 2: bad.append((how, 'chain too long', b['deep']))
    for k in sorted(set(a) | set(b)):
        if k == 'deep': continue
        if k == 'mtimes' and k in a and k in b and len(a[k]) == len(b[k]) and all(abs(x - y) <= 3 for x, y in zip(a[k], b[k])): continue   # the clock moves between the two runs
        if a.get(k) != b.get(k): x, y = a.get(k), b.get(k); bad.append((how, k, (len(x - y), len(y - x)) if isinstance(x, set) and isinstance(y, set) else (str(x)[:150], str(y)[:150])))
    packs += len(a.get('pack', ())); crufts += len(a.get('cruft', ())); drops += len(before) - len(a.get('pack', ())) - len(a.get('cruft', ())); logs += oldlogs - sum(len(v) for k, v in a.items() if k.startswith('logs/'))
import collections, re; used = collections.Counter(' '.join(l.split()[:3]) for l in open(USED)) if os.path.exists(USED) else {}
if not bad: shutil.rmtree(d)
print('seed', seed, 'repos', n, 'kept', packs, 'cruft', crufts, 'dropped', drops, 'log bytes expired', logs, 'original used for', dict(used), 'bad', str(bad[:4])[:500], d if bad else '')
