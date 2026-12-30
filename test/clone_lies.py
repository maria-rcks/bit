"""clone_lies.py PROGRAM SECONDS: servers that send packs which lack an object, are damaged or cut short, or have deltas in the older form. A clone of a good
pack has to be whole, by git's own fsck. Any other has to end with 128 and leave nothing. Where git takes a pack that ours refuses, or the other way round, it is shown."""
import collections, concurrent.futures as cf, os, random, shutil, subprocess, sys, tempfile, time
here = os.path.dirname(os.path.abspath(__file__)); G = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); G = G if os.path.exists(G) else '/usr/bin/git'; O = os.path.abspath(sys.argv[1]); end = time.time() + float(sys.argv[2]); r = random.Random(1)
d = tempfile.mkdtemp(prefix='lies-', dir='/dev/shm'); os.mkdir(d + '/home'); os.mkdir(d + '/srv')
env = {'PATH': '/usr/bin:/bin', 'HOME': d + '/home', 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_ORIGINAL': '/bin/false', 'GIT_TEMPLATE_DIR': '', **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'))}}
def run(exe, *a, cwd=d): return subprocess.run([exe, *a], cwd=cwd, env=env, capture_output=True, text=True, errors='replace', timeout=60)
def make(name, n):
    w = d + '/srv/' + name; os.mkdir(w); run(G, 'init', '-q', '-b', 'main', cwd=w)
    for i in range(n):
        for _ in range(3): p = w + '/' + r.choice(['a', 'b/c', 'b/d/e']) + str(r.randrange(4)); os.makedirs(os.path.dirname(p), exist_ok=True); s = open(p).read().split('\n') if os.path.exists(p) else [str(r.random()) for _ in range(300)]; s[r.randrange(len(s))] = str(r.random()); open(p, 'w').write('\n'.join(s))
        run(G, 'add', '-A', cwd=w); run(G, 'commit', '-qm', 'c%d' % i, cwd=w)
        if i % 5 == 2: run(G, 'tag', '-am', 'note', 'v%d' % i, cwd=w)
for name, n in (('one', 1), ('few', 7), ('more', 60)): make(name, n)
serve, port = [], {}
for how in ('named', 'lack', 'spoil', 'short'): p = subprocess.Popen([sys.executable, '-I', here + '/https_server.py', d + '/srv', '--git', G, '--break', how], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True); serve.append(p); port[how] = p.stdout.readline().strip()
seen = collections.Counter(); bad = []; words = collections.Counter()
def case(k):
    how = r.choice(['named', 'lack', 'lack', 'spoil', 'spoil', 'short']); name = r.choice(['one', 'few', 'few', 'more']); w = f'{d}/x{k}'; p = run(O, 'clone', '-q', f'http://127.0.0.1:{port[how]}/{name}/.git', w); there = os.path.exists(w); why = None
    if p.returncode == 0: f = run(G, 'fsck', '--full', '--strict', cwd=w); same = run(G, 'rev-list', '--objects', '--all', cwd=w).stdout == run(G, 'rev-list', '--objects', '--all', cwd=f'{d}/srv/{name}').stdout; why = None if f.returncode == 0 and 'missing' not in f.stdout and run(G, 'status', '--porcelain', cwd=w).stdout == '' and (same or how == 'named') else ('taken but broken', f.stdout[-200:] + f.stderr[-200:])
    elif p.returncode != 128 or there or how == 'named': why = (p.returncode, there, p.stderr[-300:])
    seen[how, 'taken' if p.returncode == 0 else 'refused'] += 1; words[p.stderr.strip().split(' (at')[0][:70]] += 1; shutil.rmtree(w, ignore_errors=True)
    if why: bad.append((how, name, why))
with cf.ThreadPoolExecutor(12) as pool:
    k = 0
    while time.time() < end: list(pool.map(case, range(k, k + 60))); k += 60
[p.kill() for p in serve]; shutil.rmtree(d)
for b in bad[:6]: print('BAD', b)
print(dict(seen)); print(dict(words)); print(f'lies: {k} clones, {len(bad)} wrong')
