"""Readers while a clean-up moves every object. A second process takes the objects from loose files into a pack, from one pack into the next and
back, in the order `gc` does it: what is new is there before what is old goes, so every object is in the store at every moment. A command that
misses one gave up too early. There is no other git to help: calling it is a failure too. Commands that write do so beside it, each group in a
worktree of its own, while refs are packed and their locks are held for some milliseconds, as a clean-up does: they have to wait for those.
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
    ['cat-file', '--batch'], ['cat-file', '--batch-check'], ['blame', 'a/f'], ['grep', '-c', 'change', 'HEAD~2'], ['ls-tree', '-r', '-l', 'HEAD~3'], ['rev-parse', 'HEAD~3^{tree}'], ['rev-list', '--count', 'HEAD'], ['describe', 'HEAD'], ['name-rev', '--refs=refs/heads/main', 'HEAD~3'], ['merge-base', 'HEAD', 'other'], ['merge-tree', 'HEAD', 'other'], ['archive', 'HEAD~3'], ['range-diff', 'HEAD~5..HEAD~3', 'HEAD~4..HEAD~2'], ['diff-tree', '-r', '-p', 'HEAD~1'], ['for-each-ref', '--format=%(refname) %(objecttype) %(subject)', 'refs/heads/main', 'refs/heads/other', 'refs/tags/v3'], ['shortlog', '-s', 'HEAD'], ['branch', '-v', '--list', 'main'], ['tag', '-n', '-l', 'v*'], ['write-tree']]
# What these say changes all the time, but they have to say it.
LISTS = [['count-objects', '-v'], ['worktree', 'list', '--porcelain'], ['branch', '-v'], ['branch', '-a'], ['log', '--all', '--oneline', '-3'], ['for-each-ref'], ['show-ref'], ['cat-file', '--batch-all-objects', '--batch-check'], ['rev-parse', '--short', 'HEAD~3'], ['log', '-3', '--decorate']]
want = {tuple(a): run(*a, inp=every if '--batch' in ' '.join(a) else b'') for a in READS}; tips = [run('rev-parse', x).stdout.decode().strip() for x in ('other', 'main')]; tree = {}
for t in tips: tree[t] = run('ls-tree', '-r', t).stdout
# Commands that look up a base, write objects and move refs. Each starts from the same state, and its tree is known.
def ready(at, b, exe=O): return [run(*a, exe=exe, cwd=at) for a in (['checkout', '-q', '-f', b], ['reset', '-q', '--hard', 'start'])]
def edit(at): open(at + '/top', 'a').write('mine\n')
run('branch', 'start', 'HEAD~1'); run('worktree', 'add', '-q', '-b', 'more', d + '/more', 'HEAD~2'); open(d + '/more/theirs', 'w').write('theirs\n'); run('add', '-A', cwd=d + '/more'); run('commit', '-qm', 'theirs', cwd=d + '/more'); run('config', 'pull.rebase', 'false')
WRITES = {'merge': [['merge', '-q', '--no-edit', 'more']], 'pull': [['pull', '-q', '--no-edit', w, 'more']], 'pull --rebase': [['pull', '-q', '--rebase', w, 'more']], 'cherry-pick': [['cherry-pick', 'more']], 'revert': [['revert', '--no-edit', 'HEAD']], 'rebase': [['rebase', '-q', 'more']], 'stash': [None, ['stash', '-q'], ['stash', 'pop', '-q']], 'commit': [None, ['commit', '-qam', 'mine']], 'amend': [None, ['commit', '-q', '--amend', '-am', 'mine']], 'branch': [['branch', '-f', 'spare-NAME', 'more'], ['branch', '-D', 'spare-NAME']], 'tag': [['tag', '-f', 'spare-NAME', 'more'], ['tag', '-d', 'spare-NAME']], 'update-ref': [['update-ref', 'refs/x/NAME', 'more'], ['update-ref', '-d', 'refs/x/NAME']], 'reset': [['reset', '-q', '--hard', 'more']], 'switch -c': [['switch', '-q', '-C', 'spare-NAME', 'more']], 'fetch': [['fetch', '-q', w, '+more:refs/remotes/NAME/x']]}
def tree_of(at): return run('add', '-A', cwd=at), run('write-tree', cwd=at).stdout
done, names = {}, ['m0', 'm1']; [run('worktree', 'add', '-q', '-b', b, f'{d}/{b}', 'start') for b in names]
for k, steps in WRITES.items(): at = d + '/m0'; ready(at, 'm0', G); [edit(at) if x is None else run(*[y.replace('NAME', 'm0') for y in x], cwd=at) for x in steps]; done[k] = tree_of(at)[1]
# In a quiet repository ours has to do each of them.
for k, steps in WRITES.items():
    at = d + '/m1'; quiet = ready(at, 'm1') + [run(*[y.replace('NAME', 'm1') for y in x], exe=O, cwd=at) for x in steps if x or edit(at)]
    for x in quiet: x.returncode and print('NOT OURS', k, x.args[1:], x.returncode, x.stderr[-200:])
# Half-finished files of a clean-up are counted like git does, and don't make a command give up.
left = [f'{w}/.git/objects/{f}' for f in ('pack/tmp_pack_x', 'pack/.tmp-1-pack-x.pack', 'pack/pack-' + '1' * 40 + '.pack', 'pack/pack-' + '2' * 40 + '.rev', 'pack/pack-' + '3' * 40 + '.idx', 'ab/tmp_obj_x')]
os.makedirs(w + '/.git/objects/ab', exist_ok=True); [open(f, 'wb').write(b'x' * 999) for f in left]
for at in (w, d + '/m1'):
    for a in (['count-objects'], ['count-objects', '-v'], ['count-objects', '-vH']):
        x, y = run(*a, cwd=at), run(*a, exe=O, cwd=at); s = lambda p: (p.returncode, p.stdout, sorted(p.stderr.splitlines())); s(x) == s(y) or print('NOT THE SAME', a, at, s(x), s(y))
[os.unlink(f) for f in left]
def locks():
    """What packing refs and trimming reflogs does to others: refs change their place, and every lock is taken for a moment."""
    q = random.Random(5); g = w + '/.git'
    while not over.is_set():
        x = q.random()
        if x < .3: run('pack-refs', '--all', '--prune')
        elif x < .36:
            # Files that a clean-up hasn't finished.
            os.makedirs(g + '/objects/ab', exist_ok=True); [open(f, 'wb').write(b'x' * 999) for f in left]; time.sleep(q.choice([.01, .05, .2])); [os.unlink(f) for f in left]
        elif x < .5: [run('update-ref', *y) for y in (['refs/heads/brief', 'start'], ['-d', 'refs/heads/brief'])]
        elif x < .6: run('worktree', 'add', '-q', '--detach', d + '/brief', 'start'); run('worktree', 'remove', '--force', d + '/brief')
        else:
            f = q.choice(['packed-refs', 'refs/heads/m0', 'refs/heads/m1', 'refs/heads/spare-m0', 'refs/heads/spare-m1', 'refs/stash', 'worktrees/m0/HEAD', 'worktrees/m1/HEAD', 'refs/remotes/m0/x', 'refs/tags/spare-m1', 'refs/x/m0']); p = f'{g}/{f}.lock'
            try: os.makedirs(os.path.dirname(p), exist_ok=True); os.close(os.open(p, os.O_CREAT | os.O_EXCL)); time.sleep(q.choice([.002, .01, .03, .06])); os.unlink(p)
            except OSError: pass
        time.sleep(q.choice([0, .005, .02]))
[os.unlink(x) for x in ()]; t1 = threading.Thread(target=locks); t0 = threading.Thread(target=churn); t0.start(); t1.start(); bad, n, lock, end = [], collections.Counter(), threading.Lock(), time.time() + LONG
def note(a, slow, why): 
    with lock: bad.append((' '.join(a), slow, why))
def reader(j):
    q = random.Random(j)
    while time.time() < end:
        if q.random() < .2:
            a = q.choice(LISTS); slow = bool(S) and q.random() < .7; x = run(*a, exe=O, slow=slow); n[a[0]] += 1; x.returncode and note(a, slow, (x.returncode, x.stdout[-80:], x.stderr[-200:])); continue
        a = q.choice(READS); slow = bool(S) and q.random() < .7; x = run(*a, exe=O, slow=slow, inp=every if '--batch' in ' '.join(a) else b''); y = want[tuple(a)]; n[a[0]] += 1
        if (x.returncode, x.stdout) != (y.returncode, y.stdout): note(a, slow, (x.returncode, x.stdout[:80], x.stderr[-200:]))
def walker(j):
    """Goes from commit to commit. The files are checked by hashing them here, without the store."""
    q = random.Random(j); at = side if j % 2 else d + '/third'
    while time.time() < end:
        t = q.choice(tips); a = q.choice([['checkout', '-q', '--detach', t], ['switch', '-q', '--detach', t], ['reset', '-q', '--hard', t], ['checkout', '-qf', '--detach', t]]); slow = bool(S) and q.random() < .7; x = run(*a, exe=O, cwd=at, slow=slow); n[a[0]] += 1
        have = b''.join(b'%s blob %s\t%s\n' % (l.split()[0], run('hash-object', l.split(b'\t')[1].decode(), cwd=at).stdout.strip(), l.split(b'\t')[1]) for l in tree[t].splitlines())
        if x.returncode or have != tree[t]: note(a, slow, (x.returncode, x.stdout[:80], x.stderr[-300:], 'files differ' if have != tree[t] else ''))
shared = threading.Lock()
def writer(b):
    q = random.Random(b); at = f'{d}/{b}'
    while time.time() < end:
        for x in ready(at, b): x.returncode and note(['start over'], False, (x.returncode, x.stderr[-300:]))
        k = q.choice(list(WRITES)); slow = bool(S) and q.random() < .5; said = []
        # All worktrees have one list of stashes.
        k == 'stash' and shared.acquire()
        for x in WRITES[k]:
            if x is None: edit(at); continue
            y = run(*[z.replace('NAME', b) for z in x], exe=O, cwd=at, slow=slow); n[k] += 1
            if y.returncode: note(x, slow, (y.returncode, y.stdout[-80:], y.stderr[-300:])); break
        else:
            t = run('write-tree', exe=O, cwd=at) if k != 'stash' else None
            if t and t.stdout != done[k]: note([k], slow, ('another tree', t.returncode, t.stdout, done[k]))
        k == 'stash' and shared.release()
        for f in ('rebase-merge', 'MERGE_HEAD', 'CHERRY_PICK_HEAD', 'REVERT_HEAD', 'sequencer', 'index.lock'):
            p = f'{w}/.git/worktrees/{b}/{f}'; shutil.rmtree(p) if os.path.isdir(p) else os.path.exists(p) and os.unlink(p)
ts = [threading.Thread(target=writer, args=(b,)) for b in names] + [threading.Thread(target=reader, args=(j,)) for j in range(int(os.environ.get('JOBS', 3)))] + [threading.Thread(target=walker, args=(j,)) for j in range(2)]; [t.start() for t in ts]; [t.join() for t in ts]; over.set(); t0.join(); t1.join()
for k, v in collections.Counter((a, slow) for a, slow, _ in bad).most_common(12): print(v, k)
for x in bad[:int(os.environ.get('SHOW', 4))]: print('MISSED', x)
print(f'reads: {sum(n.values())} commands, {len(bad)} wrong, {rounds[0]} rounds of the clean-up{"" if S else ", without strace"}'); shutil.rmtree(d); sys.exit(bool(bad))
