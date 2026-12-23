"""packing.py [SECONDS]: refs are packed again and again while others read them. A ref must never answer with a value older than it had when the
reading began, and never be missing. Ours, or real git with SPOIL=git; made-up data."""
import collections, os, shutil, subprocess, sys, tempfile, threading, time
R = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = R if os.environ.get('SPOIL') == 'git' else os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/dist/git'); d = tempfile.mkdtemp(prefix='pk-', dir='/dev/shm'); g = d + '/r'; secs = float(sys.argv[1]) if sys.argv[1:] else 15
env = {'PATH': '/usr/bin:/bin', 'HOME': d, 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_ORIGINAL': R, 'BLOOD_GIT_SLOW': '1', 'HANDOFF': d + '/hand', **{f'GIT_{w}_{k}': 'a' for w in ('AUTHOR', 'COMMITTER') for k in ('NAME', 'EMAIL')}}
def run(exe, *a): r = subprocess.run([exe, *a], cwd=g, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL); return r.returncode, r.stdout.strip(), r.stderr.strip()
os.mkdir(g); run(R, 'init', '-q', '-b', 'main'); open(g + '/a', 'w').write('1'); run(R, 'add', 'a'); run(R, 'commit', '-qm', 'x'); tree = run(R, 'rev-parse', 'HEAD^{tree}')[1]; ids = [run(R, 'rev-parse', 'HEAD')[1]]
# All commits exist beforehand; each has a file of its own, so `status` shows a wrong one.
for i in range(400):
    b = subprocess.run([R, 'hash-object', '-w', '--stdin'], cwd=g, env=env, input=str(i), capture_output=True, text=True).stdout.strip(); t = subprocess.run([R, 'mktree'], cwd=g, env=env, input=f'100644 blob {b}\ta\n', capture_output=True, text=True).stdout.strip(); ids.append(run(R, 'commit-tree', t, '-p', ids[-1], '-m', f'c{i}')[1])
for i in range(300): run(R, 'update-ref', f'refs/heads/other/{i}', ids[0])
place = {x: i for i, x in enumerate(ids)}; now = [0]; stop = time.time() + secs; n = collections.Counter(); bad = []
def write():
    i = 0
    while time.time() < stop: i = (i + 1) % len(ids); i = i or 1; order[ids[i]] = now[0] + 1; run(R, 'update-ref', 'refs/heads/main', ids[i]); now[0] += 1; run(R, 'pack-refs', '--all')
order = {ids[0]: 0}
def read(k):
    while time.time() < stop:
        for name, a in (('rev-parse', ('rev-parse', 'HEAD')), ('log', ('log', '-1', '--format=%H')), ('for-each-ref', ('for-each-ref', '--format=%(objectname)', 'refs/heads/main')), ('rev-parse main', ('rev-parse', '--verify', 'main'))):
            before = now[0]; s, out, err = run(O, *a); n[name] += 1
            if s or out not in place: bad.append(f'MISSING {name}: {s} {out[:60]} {err[:100]}')
            elif order.get(out, 10**9) < before: bad.append(f'OLD {name}: {before - order[out]} changes old')
w = threading.Thread(target=write); rs = [threading.Thread(target=read, args=(k,)) for k in range(6)]; [t.start() for t in (w, *rs)]; [t.join() for t in (w, *rs)]
print('\n'.join(f'{v} x {k}' for k, v in collections.Counter(bad).most_common(8))); print(f'packing: {sum(n.values())} answers during {now[0]} changes, {len(bad)} wrong'); shutil.rmtree(d); sys.exit(bool(bad) or len(n) < 4)
