"""Readers while a clean-up moves every object. A second process takes the objects from loose files into a pack, from one pack into the next and
back, in the order `gc` does it: what is new is there before what is old goes, so every object is in the store at every moment. A command that
misses one gave up too early. There is no other git to help: calling it is a failure too.
With strace every file a reader opens takes a few milliseconds more, so all of this happens between two of its steps.
Args: BIN [SECONDS] [SEED]. STRACE names the program, DELAY the microseconds, SHOW how many failures to print."""
import collections, os, random, shutil, subprocess, sys, tempfile, threading, time
here = os.path.dirname(os.path.abspath(__file__)); O = os.path.abspath(sys.argv[1]); LONG = float(sys.argv[2]) if len(sys.argv) > 2 else 40; r = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 1); G = os.environ.get('GIT', '/usr/bin/git')
S = os.environ.get('STRACE') or shutil.which('strace'); DELAY = os.environ.get('DELAY', '1500'); d = tempfile.mkdtemp(prefix='reads-', dir='/dev/shm')
env = {'PATH': '/usr/bin:/bin', 'HOME': d, 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_ORIGINAL': here + '/exit97', **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'), ('DATE', '1700000000 +0000'))}}
def run(*a, exe=G, cwd=None, slow=False, inp=None): return subprocess.run([*([S, '-f', '-qq', '-o', '/dev/null', '-e', 'trace=open,openat', '-e', f'inject=open,openat:delay_enter={DELAY}'] if slow else []), exe, *a], cwd=cwd or w, env={**env, **({'LD_LIBRARY_PATH': os.environ['LD_LIBRARY_PATH']} if slow and 'LD_LIBRARY_PATH' in os.environ else {})}, input=inp, capture_output=True)
w, side = d + '/w', d + '/side'; os.mkdir(w); run('init', '-q', '-b', 'main'); run('config', 'gc.auto', '0')
for c in range(8):
    for f in ('top', 'a/f', 'a/b/g', 'c/h', f'c/n{c}'):
        os.makedirs(os.path.dirname(f'{w}/{f}'), exist_ok=True); l = open(f'{w}/{f}').read().split('\n') if os.path.exists(f'{w}/{f}') else [f'{f} {i}' for i in range(40)]; l[r.randrange(40)] = f'change {c} {r.random()}'; open(f'{w}/{f}', 'w').write('\n'.join(l))
    run('add', '-A'); run('commit', '-qm', f'c{c}'); c == 3 and run('tag', '-am', 'note', 'v3')
run('branch', 'other', 'HEAD~4'); run('worktree', 'add', '-q', side, 'other'); run('worktree', 'add', '-q', '--detach', d + '/third', 'HEAD~2')
# What a clean-up would make: the same objects loose, and in packs with different names.
obj = w + '/.git/objects'; loose = d + '/loose'; shutil.copytree(obj, loose); packs = []; ids = subprocess.run([G, 'cat-file', '--batch-all-objects', '--batch-check=%(objectname)'], cwd=w, env=env, capture_output=True, text=True).stdout
for k in range(6): x = run('hash-object', '-w', '--stdin', inp=b'only in pack %d' % k).stdout.decode(); os.makedirs(f'{d}/packs', exist_ok=True); packs.append(run('pack-objects', '-q', d + '/packs/pack', inp=(ids + x).encode()).stdout.decode().strip())
files = [os.path.relpath(os.path.join(p, f), loose) for p, _, fs in os.walk(loose) for f in fs if len(os.path.basename(p)) == 2]; shutil.rmtree(obj); shutil.copytree(loose, obj); os.makedirs(obj + '/pack', exist_ok=True); over = threading.Event(); rounds = [0]
def churn():
    q = random.Random(9); rest = lambda: time.sleep(q.choice([0, 0, .001, .004, .02]))
    def put(src, dst): os.makedirs(os.path.dirname(dst), exist_ok=True); os.link(src, dst + '.new'); os.rename(dst + '.new', dst)
    def bring(k): [put(f'{d}/packs/pack-{packs[k]}.{e}', f'{obj}/pack/pack-{packs[k]}.{e}') for e in ('pack', 'idx')]
    def drop(k): [os.unlink(f'{obj}/pack/pack-{packs[k]}.{e}') for e in q.choice([('idx', 'pack'), ('pack', 'idx')])]
    while not over.is_set():
        k = q.randrange(6); bring(k); rest(); [os.unlink(f'{obj}/{f}') for f in files]; rest()
        for _ in range(q.randrange(4)): n = (k + q.randrange(1, 6)) % 6; bring(n); rest(); drop(k); k = n; rest()
        [put(f'{loose}/{f}', f'{obj}/{f}') for f in files]; rest(); drop(k); rest(); rounds[0] += 1
b = run('rev-parse', 'HEAD~2:a/f').stdout.decode().strip(); every = ''.join(l[:40] + '\n' for l in ids.splitlines()).encode()
READS = [['diff', 'HEAD~3'], ['diff', '--stat', 'HEAD~5', 'HEAD'], ['diff', '--stat', 'HEAD~1'], ['log', '-p', '-5'], ['log', '--stat'], ['log', '--oneline'], ['log', '-Schange', '--oneline'], ['log', '--follow', '--format=%s', '--', 'a/f'], ['show', 'HEAD~2'], ['show', 'v3'], ['show', 'HEAD~4:top'], ['status'], ['status', '--porcelain=v2', '-b'], ['cat-file', '-p', b], ['cat-file', '-s', b], ['cat-file', '-t', b], ['cat-file', '-e', b],
    ['cat-file', '--batch'], ['cat-file', '--batch-check'], ['blame', 'a/f'], ['grep', '-c', 'change', 'HEAD~2'], ['ls-tree', '-r', '-l', 'HEAD~3'], ['rev-parse', 'HEAD~3^{tree}'], ['rev-list', '--count', 'HEAD'], ['describe', 'HEAD'], ['name-rev', 'HEAD~3'], ['merge-base', 'HEAD', 'other'], ['merge-tree', 'HEAD', 'other'], ['archive', 'HEAD~3'], ['range-diff', 'HEAD~5..HEAD~3', 'HEAD~4..HEAD~2'], ['diff-tree', '-r', '-p', 'HEAD~1'], ['for-each-ref', '--format=%(refname) %(objecttype) %(subject)'], ['shortlog', '-s', 'HEAD'], ['branch', '-v', '--list', 'main'], ['tag', '-n'], ['write-tree']]
want = {tuple(a): run(*a, inp=every if '--batch' in ' '.join(a) else b'') for a in READS}; tips = [run('rev-parse', x).stdout.decode().strip() for x in ('other', 'main')]; tree = {}
for t in tips: tree[t] = run('ls-tree', '-r', t).stdout
[os.unlink(x) for x in ()]; t0 = threading.Thread(target=churn); t0.start(); bad, n, lock, end = [], collections.Counter(), threading.Lock(), time.time() + LONG
def note(a, slow, why): 
    with lock: bad.append((' '.join(a), slow, why))
def reader(j):
    q = random.Random(j)
    while time.time() < end:
        a = q.choice(READS); slow = bool(S) and q.random() < .7; x = run(*a, exe=O, slow=slow, inp=every if '--batch' in ' '.join(a) else b''); y = want[tuple(a)]; n[a[0]] += 1
        if (x.returncode, x.stdout) != (y.returncode, y.stdout): note(a, slow, (x.returncode, x.stdout[:80], x.stderr[-200:]))
def walker(j):
    """Goes from commit to commit. The files are checked by hashing them here, without the store."""
    q = random.Random(j); at = side if j % 2 else d + '/third'
    while time.time() < end:
        t = q.choice(tips); a = q.choice([['checkout', '-q', '--detach', t], ['switch', '-q', '--detach', t], ['reset', '-q', '--hard', t], ['checkout', '-qf', '--detach', t]]); slow = bool(S) and q.random() < .7; x = run(*a, exe=O, cwd=at, slow=slow); n[a[0]] += 1
        have = b''.join(b'%s blob %s\t%s\n' % (l.split()[0], run('hash-object', l.split(b'\t')[1].decode(), cwd=at).stdout.strip(), l.split(b'\t')[1]) for l in tree[t].splitlines())
        if x.returncode or have != tree[t]: note(a, slow, (x.returncode, x.stdout[:80], x.stderr[-300:], 'files differ' if have != tree[t] else ''))
ts = [threading.Thread(target=reader, args=(j,)) for j in range(int(os.environ.get('JOBS', 3)))] + [threading.Thread(target=walker, args=(j,)) for j in range(2)]; [t.start() for t in ts]; [t.join() for t in ts]; over.set(); t0.join()
for k, v in collections.Counter((a, slow) for a, slow, _ in bad).most_common(12): print(v, k)
for x in bad[:int(os.environ.get('SHOW', 4))]: print('MISSED', x)
print(f'reads: {sum(n.values())} commands, {len(bad)} wrong, {rounds[0]} rounds of the clean-up{"" if S else ", without strace"}'); shutil.rmtree(d); sys.exit(bool(bad))
