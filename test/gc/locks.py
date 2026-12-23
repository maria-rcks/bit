# Locks left behind on refs, on packed-refs, and on gc itself. With a locked ref ours packs, lets nothing go, names every lock with its age and exits 128. Args: none. BIT names the program.
import os, shutil, subprocess, tempfile, threading, time
G = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + '/dist/git'); T = tempfile.mkdtemp(prefix='locks', dir='/dev/shm'); old = int(time.time()) - 200 * 86400; os.mkdir(T + '/home')
env = dict(PATH='/usr/bin:/bin', HOME=T + '/home', BLOOD_GIT_ORIGINAL=G, GIT_AUTHOR_NAME='a', GIT_AUTHOR_EMAIL='a@b', GIT_COMMITTER_NAME='a', GIT_COMMITTER_EMAIL='a@b', GIT_AUTHOR_DATE='%d +0000' % old, GIT_COMMITTER_DATE='%d +0000' % old)
def run(d, *a, p=G): return subprocess.run([p, *a], cwd=d, env=env, capture_output=True, text=True)
def g(d, *a): r = run(d, *a); assert r.returncode == 0, (a, r.stderr); return r.stdout.strip()
B = T + '/base'; os.mkdir(B); g(B, 'init', '-q', '-b', 'main')
for i in range(4): open(B + '/f', 'w').write('%d\n' % i); g(B, 'add', 'f'); g(B, 'commit', '-qm', 'c%d' % i); g(B, 'repack', '-dq') if i % 2 else None
g(B, 'branch', 'work'); g(B, 'worktree', 'add', '-q', '-b', 'side', T + '/side'); lost = g(B, 'commit-tree', 'HEAD^{tree}', '-p', 'HEAD', '-m', 'lost'); logged = g(B, 'commit-tree', 'HEAD^{tree}', '-p', 'HEAD', '-m', 'logged')
g(B, 'update-ref', 'refs/heads/work', logged); g(B, 'update-ref', 'refs/heads/work', 'HEAD'); g(B, 'update-ref', '--create-reflog', 'refs/remotes/origin/x', 'HEAD')
for r, _, fs in os.walk(B + '/.git/objects'):
    for f in fs: os.utime(r + '/' + f, (old, old))
def objects(d): return set(g(d, 'cat-file', '--batch-all-objects', '--batch-check=%(objectname)').split())
def tree(d, top): return {os.path.relpath(r + '/' + f, d): open(r + '/' + f, 'rb').read() for r, _, fs in os.walk(d + top) for f in fs}
bad = n = 0
def check(name, ok, *more):
    global bad, n; n += 1
    if not ok: bad += 1; print('WRONG', name, *more)
def fresh(name): d = T + '/' + name; shutil.copytree(B, d); return d
def lock(d, path, age): p = d + '/.git/' + path + '.lock'; os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').close(); os.utime(p, (time.time() - age,) * 2); return p
all_ = objects(B); W = os.listdir(B + '/.git/worktrees')[0]
refs = {'ref': ['refs/heads/work'], 'remote': ['refs/remotes/origin/x'], 'HEAD': ['HEAD'], 'worktree': ['worktrees/%s/HEAD' % W], 'three': ['refs/heads/work', 'refs/remotes/origin/x', 'HEAD']}
for name, paths in refs.items():
    for words in (['gc'], ['gc', '--prune=now'], ['-c', 'gc.autoPackLimit=1', 'maintenance', 'run', '--auto']):
        d = fresh('%s-%d' % (name, n)); at = [lock(d, p, 12 * 86400 + 60) for p in paths]; logs = tree(d, '/.git/logs'); r = run(d, *words, p=O); what = (name, words[-1])
        check(what, r.returncode == (1 if 'maintenance' in words else 128), 'exit', r.returncode, r.stderr[-300:])
        check(what, objects(d) == all_, 'objects gone', len(all_ - objects(d))); check(what, tree(d, '/.git/logs') == logs, 'a reflog changed'); check(what, all(os.path.exists(p) for p in at), 'a lock is gone')
        check(what, all("%s' is 12 days old" % p in r.stderr for p in at) and r.stderr.count('cannot lock ref') == len(at), r.stderr)
        check(what, len([f for f in os.listdir(d + '/.git/objects/pack') if f.endswith('.pack')]) == 2 and '0 objects' in g(d, 'count-objects'), 'not packed', os.listdir(d + '/.git/objects/pack')); check(what, run(d, 'fsck', '--full').returncode == 0, 'fsck'); check(what, not os.path.exists(d + '/.git/gc.pid'), 'gc.pid stays')
        for p in at: os.replace(p, T + '/moved')
        r = run(d, 'gc', '--prune=now', '--quiet', p=O); check(what, r.returncode == 0 and lost not in objects(d) and logged not in objects(d), 'afterwards', r.returncode, r.stderr)
d = fresh('packed'); p = lock(d, 'packed-refs', 3 * 3600 + 5); was = tree(d, '/.git'); r = run(d, 'gc', p=O); check('packed-refs', r.returncode == 128 and "packed-refs.lock' is 3 hours old" in r.stderr and tree(d, '/.git') == was, r.returncode, r.stderr)
d = fresh('short'); p = lock(d, 'refs/heads/work', 0); threading.Timer(.4, lambda: os.replace(p, T + '/moved')).start(); r = run(d, 'gc', '--prune=now', p=O); check('a lock for 0.4 s', r.returncode == 0 and lost not in objects(d), r.returncode, r.stderr)
for path, words, code in (('gc.pid', ['gc', '--auto'], 128), ('gc.pid', ['maintenance', 'run', '--auto'], 1), ('objects/maintenance', ['maintenance', 'run', '--auto'], 1)):
    for age, want, said in ((60, 0, ''), (3 * 86400 + 5, code, "%s.lock' is 3 days old" % path)):
        d = fresh('own-%d' % n); lock(d, path, age); r = run(d, '-c', 'gc.autoPackLimit=1', '-c', 'gc.autoDetach=false', *words, p=O); check((path, words, age), r.returncode == want and (said in r.stderr if said else 'Unable' not in r.stderr) and objects(d) == all_, r.returncode, r.stderr)
# Somebody deletes refs all the time: the lock of `packed-refs` is nearly always there, and never old. gc has to do its work all the same, and may leave the refs unpacked.
d = T + '/busy'; shutil.copytree(B, d); g(d, 'pack-refs', '--all'); lost = g(d, 'commit-tree', 'HEAD^{tree}', '-m', 'held by a loose ref'); g(d, 'update-ref', 'refs/heads/loose', lost); lock = d + '/.git/packed-refs.lock'; stop = []
def hold():
    while not stop:
        try: os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
        except FileExistsError: time.sleep(.001); continue
        time.sleep(.04); os.replace(lock, T + '/was-lock'); time.sleep(.0005)
t = threading.Thread(target=hold, daemon=True); t.start(); r = [run(d, 'gc', '--quiet', p=O) for _ in range(5)]; stop.append(1); t.join()
check('busy packed-refs', all(x.returncode == 0 for x in r), [(x.returncode, x.stderr[-160:]) for x in r if x.returncode][:1]); check('busy packed-refs', run(d, 'cat-file', '-e', lost).returncode == 0 and run(d, 'fsck').returncode == 0, 'lost')
print(n, 'checks,', bad, 'wrong')
