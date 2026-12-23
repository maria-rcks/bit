"""Ours and git at once in one working tree: commits, adds, branch switches and status.

Every commit that ended with 0 has to be in the history, every reflog has to be a chain, and an `add` that
ended with 0 has to be in the index or a commit. git's own `commit` reads the index before it locks it and
loses such adds, so `git alone` is there to compare, and ours runs without an original to hand over to
where none may be lost. usage: race.py [SECONDS]"""
import collections, concurrent.futures as cf, os, random, shutil, subprocess, sys, tempfile, time
home = os.path.expanduser('~'); R = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/dist/git'); d = tempfile.mkdtemp(prefix='race-', dir='/dev/shm'); seconds = float(sys.argv[1]) if sys.argv[1:] else 12
env = {'PATH': os.environ['PATH'], 'HOME': d, 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_EDITOR': 'true', 'BLOOD_GIT_SLOW': os.environ.get('SLOW', '1'), 'BLOOD_GIT_ORIGINAL': os.path.dirname(os.path.abspath(__file__)) + '/original.sh', **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'))}}
def git(*a, cwd, exe=R, e={}): r = subprocess.run([exe, *a], cwd=cwd, env={**env, **e}, capture_output=True, text=True, stdin=subprocess.DEVNULL); return r.returncode, r.stdout, r.stderr
# The last one: all commits of a repository share one message file, in git too.
BUSY = ('.lock', 'cannot lock ref', 'unable to write new index', 'unable to update HEAD', 'index file', 'nothing to commit', 'nothing added', 'no changes added', 'untracked files present', 'empty commit message')
def make(w):
    git('init', '-q', '-b', 'main', w, cwd=d); git('config', 'gc.auto', '0', cwd=w); os.makedirs(w + '/k')
    for i in range(300): open(f'{w}/k/f{i}', 'w').write(str(i))
    git('add', '-A', cwd=w); git('commit', '-qm', 'first', cwd=w)
def chain(w, bad, name):
    for p, _, fs in os.walk(w + '/.git/logs'):
        for f in fs:
            l = [x.split()[:2] for x in open(f'{p}/{f}')]; b = sum(1 for x, y in zip(l, l[1:]) if x[1] != y[0])
            if b: bad.append(f'LOG broken {name}: {f} {b} times')
    f = [l for l in git('fsck', '--strict', '--no-dangling', cwd=w)[1:] if l and not l.startswith(('notice', 'dangling'))]; f and bad.append(f'FSCK {name}: {f[0][:300]}')
    left = [f for _, _, fs in os.walk(w + '/.git') for f in fs if f.endswith('.lock')]; left and bad.append(f'STALE {name}: {left}')
def commits(name, exes, adds):
    """Committers and adders in one working tree."""
    # Ours alone: a commit that loses the race for the branch goes to the original, which would lose adds. Here it just fails.
    alone = {'BLOOD_GIT_SLOW': os.environ.get('SLOW', '1'), 'BLOOD_GIT_ORIGINAL': '/bin/false'} if R not in exes else {}
    w = f'{d}/{name}'; make(w); bad = []; end = time.time() + seconds; done, added, odd = [], [], collections.Counter()
    def commit(x):
        k, exe = x; r = random.Random(k); n = 0
        while time.time() < end:
            n += 1; m = f'{k}.{n}'; a = r.choice([['-qm', m, '--allow-empty'], ['-qam', m, '--allow-empty'], ['-m', m, '--allow-empty'], ['-qm', m, '--', f'k/f{k}']]); open(f'{w}/k/f{k}', 'w').write(m); c = git('commit', *a, cwd=w, exe=exe, e=alone)
            if c[0] == 0: done.append(m)
            elif not (alone and c == (1, '', '')) and not any(b in c[1] + c[2] for b in BUSY): odd[(c[0], c[2][:160])] += 1
    def add(x):
        k, exe = x; n = 0
        while time.time() < end:
            n += 1; f = f'new{k}.{n}'; open(f'{w}/{f}', 'w').write(f); c = git('add', f, cwd=w, exe=exe, e=alone if exe == O else {})
            if c[0] == 0: added.append(f)
            elif not (alone and c == (1, '', '')) and not any(b in c[2] for b in BUSY): odd[(c[0], c[2][:160])] += 1
    def look(_):
        while time.time() < end: git('status', '--short', cwd=w, exe=random.choice(exes))
    with cf.ThreadPoolExecutor(12) as pool: list(pool.map(lambda j: j[0](j[1]), [(commit, (k, e)) for k, e in enumerate(exes * 2)][:4] + [(add, (k + 10, e)) for k, e in enumerate(adds)] + [(look, 0)]))
    said = collections.Counter(git('log', '--format=%s', cwd=w)[1].split('\n')); gone = [m for m in done if said[m] != 1]; have = set(git('ls-files', cwd=w)[1].split('\n')) | set(git('ls-tree', '-r', '--name-only', 'HEAD', cwd=w)[1].split('\n')); lost = [f for f in added if f not in have]
    # Counted, not compared by message: git reads the shared message file back and can take another commit's.
    short = len(done) + 1 - int(git('rev-list', '--count', 'HEAD', cwd=w)[1])
    if short > 0 or gone and R not in exes: bad.append(f'COMMITS LOST {name}: {short} of {len(done)}, messages gone {gone[:3]}')
    if lost and R not in exes: bad.append(f'ADDS LOST {name}: {len(lost)} of {len(added)}')
    if odd: bad.append(f'DIFF odd ends {name}: {odd.most_common(3)}')
    chain(w, bad, name); print(f'{name}: {len(done)} commits, {len(added)} adds, {len(lost)} adds gone'); return bad
def moves(name, exes):
    """Branch switches while others look and add. Whatever happens, no file may hold something nobody wrote."""
    w = f'{d}/{name}'; make(w); bad = []; good = collections.defaultdict(set); [good[f'k/f{i}'].add(str(i)) for i in range(300)]; odd = collections.Counter(); n = collections.Counter()
    for b in ('one', 'two', 'three'):
        git('checkout', '-q', '-b', b, 'main', cwd=w)
        for i in range(0, 300, 3): open(f'{w}/k/f{i}', 'w').write(b + str(i)); good[f'k/f{i}'].add(b + str(i))
        git('commit', '-qam', b, cwd=w)
    open(w + '/mine', 'w').write('my own work'); end = time.time() + seconds
    def switch(x):
        k, exe = x; r = random.Random(k)
        while time.time() < end:
            c = git(*r.choice([['checkout', '-q'], ['switch', '-q']]), r.choice(['main', 'one', 'two', 'three']), cwd=w, exe=exe); n[c[0]] += 1
            if c[0] and not any(b in c[2] for b in BUSY + ('would be overwritten', 'unable to')): odd[(c[0], c[2][:160])] += 1
    def look(k):
        while time.time() < end: git(*[['status', '--short'], ['add', 'k/f1']][k % 2], cwd=w, exe=exes[k % len(exes)])
    with cf.ThreadPoolExecutor(8) as pool: list(pool.map(lambda j: j[0](j[1]), [(switch, (k, e)) for k, e in enumerate(exes * 2)][:3] + [(look, k) for k in range(3)]))
    for f, ok in good.items():
        t = open(f'{w}/{f}').read() if os.path.exists(f'{w}/{f}') else None
        if t is not None and t not in ok: bad.append(f'HALF {name}: {f} holds {t[:40]!r}')
    if open(w + '/mine').read() != 'my own work': bad.append(f'WORK LOST {name}')
    if odd: bad.append(f'DIFF odd ends {name}: {odd.most_common(3)}')
    if git('checkout', '-q', '-f', 'main', cwd=w)[0] or git('status', '--short', '-uno', cwd=w)[1]: bad.append(f'NO WAY back {name}')
    chain(w, bad, name); print(f'{name}: {n[0]} switches, {sum(n.values()) - n[0]} refused'); return bad
with cf.ThreadPoolExecutor(6) as pool:
    jobs = [pool.submit(commits, 'both', [O, R], [O, R]), pool.submit(commits, 'ours alone', [O], [O, O]), pool.submit(commits, 'ours commit, git adds', [O], [R, R]), pool.submit(commits, 'git alone', [R], [R, R]), pool.submit(moves, 'moves', [O, R]), pool.submit(moves, 'moves of ours', [O])]
    bad = [b for j in jobs for b in j.result()]
print('\n'.join(b[:500] for b in bad)); print(f'race: {len(jobs)} groups of {seconds:.0f} s, {len(bad)} problems'); shutil.rmtree(d)
