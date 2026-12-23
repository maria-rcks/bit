# What killed commands leave in `worktrees/`, partial clones that lost their .promisor files, and the time limit. gc has to go on, keep every object, fetch nothing, and stop in time. Args: none. BIT names the program.
import os, shutil, subprocess, tempfile, time
G = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + '/dist/git'); T = tempfile.mkdtemp(prefix='left', dir='/dev/shm'); os.mkdir(T + '/home'); old = int(time.time()) - 200 * 86400
env = dict(PATH='/usr/bin:/bin', HOME=T + '/home', BLOOD_GIT_ORIGINAL=G, **{'GIT_%s_%s' % (w, k): v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'), ('DATE', '%d +0000' % old))})
def run(d, *a, p=G, **more): return subprocess.run([p, *a], cwd=d, env={**env, **more}, capture_output=True, text=True)
def g(d, *a): r = run(d, *a); assert r.returncode == 0, (a, r.stderr); return r.stdout.strip()
def objects(d): return set(run(d, 'cat-file', '--batch-all-objects', '--batch-check=%(objectname)', GIT_NO_LAZY_FETCH='1').stdout.split())
bad = n = 0
def check(name, ok, *more):
    global bad, n; n += 1
    if not ok: bad += 1; print('WRONG', name, *more)
S = T + '/server'; os.mkdir(S); g(S, 'init', '-q', '-b', 'main'); os.mkdir(S + '/d')
for i in range(6): open(S + '/d/f%d' % i, 'w').write('%d\n' % i); open(S + '/g', 'w').write('%d%d\n' % (i, i)); g(S, 'add', '-A'); g(S, 'commit', '-qm', 'c%d' % i)
for k in ('uploadpack.allowFilter', 'uploadpack.allowAnySHA1InWant'): g(S, 'config', k, 'true')

# A folder with any part of a worktree in it, but no `gitdir`. What only that part names has to stay.
for what in ('nothing', 'logs', 'HEAD', 'index', 'HEAD index', 'HEAD index commondir logs'):
    d = T + '/w-' + what.replace(' ', '-'); shutil.copytree(S, d); g(d, 'worktree', 'add', '-q', '--detach', d + '-tree'); w = d + '/.git/worktrees/' + os.listdir(d + '/.git/worktrees')[0]
    open(d + '-tree/only-here', 'w').write('staged ' + what); g(d + '-tree', 'add', 'only-here'); blob = g(d + '-tree', 'rev-parse', ':only-here'); c = g(d, 'commit-tree', 'HEAD^{tree}', '-m', 'only ' + what); open(w + '/HEAD', 'w').write(c + '\n')
    for f in os.listdir(w):
        if f not in what.split(): os.replace(w + '/' + f, T + '/moved%d-%s' % (n, f))
    for r, _, fs in os.walk(d + '/.git/objects'):
        for f in fs: os.utime(r + '/' + f, (old, old))
    kept = sorted(os.listdir(w)); r = run(d, 'gc', '--quiet', p=O); have = objects(d); check(what, r.returncode == 0, r.returncode, r.stderr); check(what, sorted(os.listdir(w)) == kept, 'the folder changed')
    if 'HEAD' in what: check(what, c in have, 'its commit is gone')
    if 'index' in what: check(what, blob in have, 'its staged file is gone')
# With `gitdir` there and `HEAD` missing it is damage, and gc stops.
d = T + '/damaged'; shutil.copytree(S, d); g(d, 'worktree', 'add', '-q', '--detach', d + '-tree'); w = d + '/.git/worktrees/' + os.listdir(d + '/.git/worktrees')[0]; os.replace(w + '/HEAD', T + '/moved-head'); r = run(d, 'gc', p=O); check('HEAD missing', r.returncode == 128, r.returncode, r.stderr)

# A blob:none clone, with and without its marks, the server there and gone.
for marks in (True, False):
    for there in (True, False):
        d = T + '/p-%d%d' % (marks, there); g(T, 'clone', '-q', '--no-local', '--filter=blob:none', '--no-checkout', 'file://' + S, d); g(d, 'read-tree', 'HEAD'); g(d, 'update-ref', 'refs/heads/mine', g(d, 'commit-tree', 'HEAD^{tree}', '-p', 'HEAD', '-m', 'mine'))
        if not marks:
            for f in os.listdir(d + '/.git/objects/pack'):
                if f.endswith('.promisor'): os.replace(d + '/.git/objects/pack/' + f, T + '/moved-' + f)
        if not there: g(d, 'config', 'remote.origin.url', 'file:///nowhere')
        was = objects(d); r = run(d, 'gc', '--quiet', p=O); check(('marks', marks, 'server', there), r.returncode == 0 and objects(d) == was, r.returncode, len(was), len(objects(d)), r.stderr)
        # The original does the work here, because of a setting we don't know.
        r = run(d, '-c', 'repack.writeBitmaps=false', 'gc', '--quiet', p=O); check(('handed over', marks, there), not objects(d) - was, 'fetched', len(objects(d) - was))

# The limit: nothing changes, and the reason is given.
d = T + '/limit'; shutil.copytree(S, d); r = subprocess.run([G, 'fast-import', '--quiet'], cwd=d, env=env, input=b''.join(b'commit refs/heads/big\ncommitter a <a@b> %d +0000\ndata 1\nx\nM 100644 inline f%d\ndata %d\n%s\n' % (old + i, i % 900, 4000, os.urandom(2000).hex().encode()) for i in range(150000))); assert r.returncode == 0
tree = lambda: sorted((p, os.path.getsize(p)) for r, _, fs in os.walk(d + '/.git') for p in (r + '/' + f for f in fs)); was = tree(); t = time.time(); r = run(d, 'gc', '--quiet', p=O, BLOOD_GIT_GC_LIMIT='1')
check('limit', r.returncode == 128 and 'gc stopped after 1 seconds, while ' in r.stderr and 'nothing was changed' in r.stderr and tree() == was and time.time() - t < 6, r.returncode, r.stderr, '%.1f s' % (time.time() - t)); r = run(d, 'gc', '--quiet', p=O, BLOOD_GIT_GC_LIMIT='0'); check('no limit', r.returncode == 0, r.stderr)
print(n, 'checks,', bad, 'wrong')
