# Kills our repack at random moments, runs real git writers beside it, and checks that no object is lost. Args: mode seed seconds
# CMD='repack -ad' or another one in place of gc: then what nobody leads to may go.
import os, random, shutil, signal, subprocess, sys, tempfile, threading, time
mode, seed, secs = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); r = random.Random(seed)
G = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); T = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + '/dist/git'); SRC = os.environ.get('SRC', os.path.expanduser('~/bit-case/src.git'))
os.environ.update(HOME='/tmp/nohome', BLOOD_GIT_ORIGINAL=G, GIT_AUTHOR_NAME='a', GIT_AUTHOR_EMAIL='a@example.com', GIT_COMMITTER_NAME='a', GIT_COMMITTER_EMAIL='a@example.com')
d = tempfile.mkdtemp(prefix='crash', dir='/dev/shm'); t0 = time.time(); bad = []; n = 0; killed = 0; made = 0
def git(*a, inp=None, cwd=None, ok=True):
    p = subprocess.run([G, *a], input=inp, cwd=cwd, capture_output=True)
    if ok and p.returncode: raise SystemExit('git %s: %s' % (a, p.stderr[-300:]))
    return p.stdout
CMD = os.environ.get('CMD', 'gc --quiet').split()
def every(repo): return set(l.split()[0] for l in git('cat-file', '--batch-all-objects', '--batch-check', cwd=repo).splitlines())
def build():
    R = d + '/base'; git('init', '-q', '-b', 'master', R); git('config', 'gc.auto', '0', cwd=R)
    tip = git('rev-list', '--skip=%d' % (r.randrange(1000, min(60000, many - 500)) if (many := int(git('rev-list', '--count', 'HEAD', cwd=SRC))) > 2000 else r.randrange(many // 3 + 1)), '-n1', 'HEAD', cwd=SRC).split()[0].decode()
    objs = [l.split()[0] for l in git('rev-list', '--objects', '-n', '400', tip, cwd=SRC).splitlines()]
    r.shuffle(objs) if seed % 2 else None
    pd = R + '/.git/objects/pack'; loose, rest = objs[:1500], objs[1500:]
    git('unpack-objects', '-q', cwd=R, inp=git('pack-objects', '-q', '--stdout', cwd=SRC, inp=b'\n'.join(loose) + b'\n'))
    for i in range(60): subprocess.run([G, 'pack-objects', '-q', '--delta-base-offset', '--threads=1', pd + '/pack'], cwd=R, check=True, capture_output=True, env=dict(os.environ, GIT_ALTERNATE_OBJECT_DIRECTORIES=SRC + '/objects'), input=b'\n'.join(dict.fromkeys(rest[i::60] + r.sample(rest, 5))) + b'\n')
    par = git('rev-list', '-n', '400', tip, cwd=SRC).decode().split()
    prev = None
    for c in reversed(par[:120]):
        t = git('rev-parse', c + '^{tree}', cwd=SRC).decode().strip()
        prev = git('commit-tree', t, '-m', 'c', *(['-p', prev] if prev else []), cwd=R).decode().strip()
    git('update-ref', 'refs/heads/master', prev, cwd=R); git('reset', '-q', '--hard', cwd=R)
    for i in range(3): git('worktree', 'add', '-q', '-b', 'w%d' % i, d + '/base-w%d' % i, cwd=R)
    old = int(time.time()) - 200 * 86400                            # reflogs that lose entries, so that gc takes their locks
    for a, _, fs in os.walk(R + '/.git/logs'):
        for f in fs:
            p = os.path.join(a, f); L = open(p).read(); h = L.split()[1]
            open(p, 'w').write(''.join('%s %s a <a@example.com> %d +0000\tcommit: old\n' % (h, h, old + i) for i in range(300)) + L)
    return R
base = build()
# The original commits point at parents that aren't here, so nothing may name them: they are unreachable with broken links.
def writers(repo, stop, log):
    k = 0
    while not stop.is_set():
        k += 1; f = '%s/n%d' % (repo, k); open(f, 'w').write('new %d %d\n' % (seed, k) * 30)
        what = k % 4
        if what == 0: log.append(git('hash-object', '-w', f, cwd=repo).strip())
        elif what == 1: git('add', f, cwd=repo); git('commit', '-q', '-m', 'x%d' % k, cwd=repo); log.append(git('rev-parse', 'HEAD', cwd=repo).strip())
        elif what == 2: git('status', '--short', cwd=repo); git('log', '-p', '-n5', cwd=repo)
        else: git('branch', 'b%d' % k, 'HEAD~%d' % r.randrange(5), cwd=repo); git('rev-list', '--objects', '--all', '--count', cwd=repo)
while time.time() - t0 < secs:
    n += 1; R = d + '/r'; shutil.rmtree(R, ignore_errors=True); shutil.copytree(base, R, symlinks=True)
    before = every(R) if CMD[0] == 'gc' else set(l.split()[0] for l in git('rev-list', '--objects', '--all', '--reflog', '--indexed-objects', cwd=R).splitlines()); log = []; stop = threading.Event(); err = []
    if mode == 'both':
        def w():
            try: writers(R, stop, log)
            except BaseException as e: err.append(str(e))
        th = threading.Thread(target=w); th.start(); time.sleep(r.random() * .1)
    for attempt in range(3):
        p = subprocess.Popen([T, *CMD], cwd=R, stderr=subprocess.PIPE, stdout=subprocess.DEVNULL)
        if mode != 'plain' and attempt < 2:
            time.sleep(r.random() ** 1.5 * .35)
            if p.poll() is None: p.send_signal(r.choice([signal.SIGKILL, signal.SIGTERM])); killed += 1
        e = p.communicate()[1]
        for _ in range(40):                                        # the lock guardian needs a moment after SIGKILL
            locks = [os.path.join(a, f) for a, _, fs in os.walk(R + '/.git') for f in fs if f.endswith('.lock')]
            if not locks or mode == 'both': break
            time.sleep(.05)
        if locks and mode != 'both': bad.append(('lock left', locks[:3]))
        odd = [x for x in os.listdir(R + '/.git/objects/pack') if x.startswith('tmp_') and '.' in x]
        if odd: bad.append(('temporary file git could read', odd[:2]))
        ff = subprocess.run([G, 'fsck', '--no-dangling'], cwd=R, capture_output=True) if attempt == 0 and mode == 'kill' else None
        if ff and b'error' in ff.stderr: bad.append(('fsck error after a kill', ff.stderr[-200:]))
        if p.returncode not in (0, -9, -15): bad.append(('rc', p.returncode, e[-200:]))
        now = every(R); lost = before - now
        if lost: bad.append(('lost', len(lost), attempt)); break
    if mode == 'both':
        stop.set(); th.join(); made += len(log); time.sleep(.1)
        locks = [os.path.join(a, f) for a, _, fs in os.walk(R + '/.git') for f in fs if f.endswith('.lock')]
        if locks: bad.append(('lock left', locks[:3]))
        if err: bad.append(('writer failed', err[0][-300:]))
        miss = set(log) - every(R)
        if miss: bad.append(('new object lost', len(miss)))
        p = subprocess.run([T, *CMD], cwd=R, capture_output=True)
        if set(log) - every(R): bad.append(('new object lost after second run', p.returncode))
    f = subprocess.run([G, 'fsck', '--connectivity-only', '--no-dangling'], cwd=R, capture_output=True)
    reach = subprocess.run([G, 'rev-list', '--objects', '--all', '--reflog', '--indexed-objects', '--quiet'], cwd=R, capture_output=True)
    if reach.returncode: bad.append(('history broken', reach.stderr[-200:]))
    left = [x for x in os.listdir(R + '/.git/objects/pack') if x.startswith('pack-') and x.endswith('.idx')]
    for x in left:
        v = subprocess.run([G, 'verify-pack', R + '/.git/objects/pack/' + x], capture_output=True)
        if v.returncode: bad.append(('bad pack', v.stderr[-200:]))
    if bad: break
if not bad: shutil.rmtree(d)
print(mode, 'seed', seed, 'rounds', n, 'killed', killed, 'objects', len(before), 'new objects', made, 'bad', bad[:3], d if bad else '')
