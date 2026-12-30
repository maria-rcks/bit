"""fetch_lies.py PROGRAM SECONDS: fetches from servers whose packs lack an object, are damaged or cut short, and fetches that are killed at a random moment. Whatever happens, the repository
has to be whole afterwards by git's own fsck, with all it had; one that ends with 0 has to have what the server has, and after a killed one git's own fetch has to work. No original is there to help."""
import collections, concurrent.futures as cf, os, random, shutil, signal, subprocess, sys, tempfile, time
here = os.path.dirname(os.path.abspath(__file__)); G = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); G = G if os.path.exists(G) else '/usr/bin/git'; O = os.path.abspath(sys.argv[1]); end = time.time() + float(sys.argv[2]); r = random.Random(2)
d = tempfile.mkdtemp(prefix='flies-', dir='/dev/shm'); os.mkdir(d + '/home'); os.mkdir(d + '/srv')
env = {'PATH': '/usr/bin:/bin', 'HOME': d + '/home', 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_ORIGINAL': '/bin/false', **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'))}}
def run(exe, *a, cwd=d): return subprocess.run([exe, *a], cwd=cwd, env=env, capture_output=True, text=True, errors='replace', timeout=60)
def grow(w, n, m):
    for i in range(m, m + n):
        for _ in range(3): p = w + '/' + r.choice(['a', 'b/c', 'b/d/e']) + str(r.randrange(4)); os.makedirs(os.path.dirname(p), exist_ok=True); s = open(p).read().split('\n') if os.path.exists(p) else [str(r.random()) for _ in range(300)]; s[r.randrange(len(s))] = str(r.random()); open(p, 'w').write('\n'.join(s))
        run(G, 'add', '-A', cwd=w); run(G, 'commit', '-qm', 'c%d' % i, cwd=w)
        if i % 4 == 2: run(G, 'tag', '-am', 'note', 'v%d' % i, cwd=w); run(G, 'branch', 'b%d' % i, cwd=w)
CASES = [(name, o) for name in ('few', 'many') for o in ([], ['--depth', '2'], ['--bare'])]
for name, n, m in (('few', 7, 4), ('many', 12, 60)):
    w = d + '/srv/' + name; os.mkdir(w); run(G, 'init', '-q', '-b', 'main', cwd=w); grow(w, n, 0)
    for k, o in enumerate(CASES): o[0] == name and '--bare' not in o[1] and run(G, 'clone', '-q', *o[1], 'file://' + w, f'{d}/base{k}')
    grow(w, m, n)
serve, port = [], {}
for how in ('lack', 'spoil', 'short', 'named', 'good'): p = subprocess.Popen([sys.executable, '-I', here + '/https_server.py', d + '/srv', '--git', G, *(['--break', how] if how != 'good' else [])], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True); serve.append(p); port[how] = p.stdout.readline().strip()
seen = collections.Counter(); bad = []; words = collections.Counter()
def refs(w): return dict(reversed(l.split(' ')) for l in run(G, 'for-each-ref', '--format=%(objectname) %(refname)', cwd=w).stdout.split('\n') if l)
def objects(w): return set(run(G, 'cat-file', '--batch-all-objects', '--batch-check=%(objectname)', cwd=w).stdout.split())
def case(k):
    q = random.Random(k); how = q.choice(['lack', 'lack', 'spoil', 'spoil', 'short', 'named', 'good', 'good', 'good']); b = q.choice([i for i, c in enumerate(CASES) if '--bare' not in c[1]]); name = CASES[b][0]; w = f'{d}/x{k}'; shutil.copytree(f'{d}/base{b}', w, symlinks=True); run(G, 'config', 'remote.origin.url', f'http://127.0.0.1:{port[how]}/{name}/.git', cwd=w)
    if q.random() < .3: run(G, 'config', 'fetch.unpackLimit', '1', cwd=w)
    was, had = refs(w), objects(w); p = subprocess.Popen([O, 'fetch', '-q', *([] if how != 'good' else q.choice([[], ['--depth=3'], ['--unshallow'] if CASES[b][1] else []])), *q.choice([[], [], ['origin', 'main']])], cwd=w, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, errors='replace'); killed = False
    if how == 'good':
        try: p.wait(q.uniform(.002, .12))
        except subprocess.TimeoutExpired: p.kill(); killed = True
    out, err = p.communicate(timeout=60); f = run(G, 'fsck', '--full', '--strict', cwd=w); now = refs(w); why = []
    if f.returncode or 'missing' in f.stdout or 'broken' in f.stdout: why.append(('not whole', f.stdout[-200:], f.stderr[-200:]))
    if had - objects(w): why.append('objects lost')
    if set(was) - set(now): why.append('refs lost')
    there = refs(f'{d}/srv/{name}')
    for n, i in now.items():
        if was.get(n) != i and i not in there.values(): why.append(('odd ref', n))
    if not killed and p.returncode == 0 and now.get('refs/remotes/origin/main') != there['refs/heads/main']: why.append('0, but nothing came')
    if not killed and p.returncode and now != was: why.append('refused, but refs moved')
    if not killed and [x for x in os.listdir(w + '/.git/objects/pack') if x.startswith('tmp')]: why.append('a temporary file stays')
    if killed: s = run(G, 'fetch', '-q', cwd=w); locks = [x for _, _, fs in os.walk(w + '/.git') for x in fs if x.endswith('.lock')]; (s.returncode or locks) and why.append(('git cannot go on', s.stderr[-200:], locks))
    seen[how, 'killed' if killed else 'taken' if p.returncode == 0 else 'refused'] += 1; words[err.strip().split(' (at')[0].replace(name, 'X')[:80]] += 1; shutil.rmtree(w, ignore_errors=True)
    if why: bad.append((k, how, CASES[b], p.returncode, killed, why, err[-200:]))
with cf.ThreadPoolExecutor(12) as pool:
    k = 0
    while time.time() < end: list(pool.map(case, range(k, k + 60))); k += 60
[p.kill() for p in serve]; shutil.rmtree(d)
for b in bad[:6]: print('BAD', b)
print(dict(seen)); print(dict(words)); print(f'lies: {k} fetches, {len(bad)} wrong')
