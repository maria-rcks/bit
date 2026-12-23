# Random partial clones: the real `git gc` on one copy, ours on the other. Args: seed seconds
# Ours may keep more than git in one way only: a local object that history reaches through promisor objects stays in the ordinary pack.
import os, random, shutil, subprocess, sys, tempfile, time
seed, secs = int(sys.argv[1]), float(sys.argv[2]); r = random.Random(seed)
G = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + '/dist/git'); now = int(time.time()); DAY = 86400
d = tempfile.mkdtemp(prefix='pcdiff', dir='/dev/shm'); H = d + '/home'; os.mkdir(H)
env = dict(PATH='/usr/bin:/bin', HOME=H, GIT_AUTHOR_NAME='a', GIT_AUTHOR_EMAIL='a@example.com', GIT_COMMITTER_NAME='a', GIT_COMMITTER_EMAIL='a@example.com')
def run(prog, *a, cwd, when=None, inp=None, extra={}):
    e = dict(env, **extra)
    if when: e['GIT_COMMITTER_DATE'] = e['GIT_AUTHOR_DATE'] = '%d +0000' % when
    return subprocess.run([prog, *a], cwd=cwd, env=e, capture_output=True, input=inp)
def git(*a, cwd, when=None, inp=None, ok=True, extra={}):
    p = run(G, *a, cwd=cwd, when=when, inp=inp, extra=extra)
    if ok and p.returncode: raise SystemExit('git %s: %s' % (a, p.stderr[-300:]))
    return p.stdout.decode().strip()
def commit(w, t, n=2):
    os.makedirs(w + '/dir', exist_ok=True)
    for _ in range(n): open(w + r.choice(['/a', '/b', '/dir/c', '/dir/d%d' % r.randrange(6)]), 'a').write('%d\n' % r.getrandbits(60) * r.randrange(1, 30))
    git('add', '-A', cwd=w); git('commit', '-q', '-m', 'm', cwd=w, when=t)
def build(W):
    t = now - r.choice([200, 100, 40]) * DAY; S = W + '/server'; U = W + '/up'; R = W + '/r'
    git('init', '-q', '-b', 'main', S, cwd=W); git('config', 'uploadpack.allowFilter', 'true', cwd=S); git('config', 'uploadpack.allowAnySHA1InWant', 'true', cwd=S); git('config', 'receive.denyCurrentBranch', 'ignore', cwd=S)
    for _ in range(r.randrange(2, 9)): t = min(now - 9, t + r.randrange(1, 9) * DAY); commit(S, t)
    git('clone', '-q', '--no-local', '--filter=' + r.choice(['blob:none', 'blob:none', 'tree:0', 'blob:limit=100']), S, R, cwd=W)
    git('config', 'gc.auto', '0', cwd=R); git('config', 'fetch.unpackLimit', str(r.choice([1, 100])), cwd=R); trees = [R]
    if r.random() < .5: git('remote', 'add', 'two', S, cwd=R); git('config', 'remote.two.promisor', 'true', cwd=R); git('config', 'remote.two.partialclonefilter', 'blob:none', cwd=R)
    for k in range(r.randrange(6, 22)):
        t = min(now - 5, t + r.randrange(1, 7) * DAY); w = r.choice(trees); x = r.randrange(13)
        if x < 4: commit(w, t)
        elif x == 4: commit(S, t); git('fetch', '-q', cwd=R, when=t)
        elif x == 5: git('push', '-q', '-f', 'origin', 'HEAD:refs/heads/p%d' % k, cwd=w, when=t)
        elif x == 6:                                               # a merge on the server that has our local commit as its parent
            if git('push', '-q', '-f', 'origin', 'HEAD:refs/heads/m', cwd=w, when=t) == '' and git('status', '--porcelain', cwd=S) == '':
                git('merge', '-q', '--no-ff', '-m', 'merge', '-X', 'ours', '--allow-unrelated-histories', 'm', cwd=S, when=t, ok=False); git('merge', '--abort', cwd=S, ok=False); git('reset', '-q', '--hard', cwd=S); git('fetch', '-q', cwd=R, when=t)
        elif x == 7: git('reset', '-q', '--hard', r.choice(['origin/main', 'HEAD~1', 'HEAD']), cwd=w, when=t, ok=False)
        elif x == 8: git('checkout', '-q', '-b', 'b%d' % k, cwd=w, when=t)
        elif x == 9 and len(trees) < 3: git('worktree', 'add', '-q', '-b', 'w%d' % k, R + '-w%d' % k, cwd=R, when=t); trees.append(R + '-w%d' % k)
        elif x == 10: git('repack', '-q', '-d', cwd=R); git('pack-refs', '--all', cwd=R)
        elif x == 11: git('tag', '-a', '-m', 't', 't%d' % k, cwd=w, when=t)
        else: git('branch', '-q', '-D', 'b%d' % r.randrange(20), cwd=R, ok=False); git('hash-object', '-w', '--stdin', cwd=R, inp=b'loose %d' % r.getrandbits(50))
    open(trees[-1] + '/staged', 'w').write('staged %d' % seed); git('add', 'staged', cwd=trees[-1])
    git('remote', 'set-url', 'origin', 'file:///nowhere', cwd=R); git('remote', 'set-url', 'two', 'file:///nowhere', cwd=R, ok=False)
    for root, _, files in os.walk(R + '/.git/objects'):
        for f in files:
            if r.random() < .7: a = now - r.choice([1, 13, 15, 60]) * DAY + r.choice([-300, 300]); os.utime(os.path.join(root, f), (a, a))
def state(R):
    s = dict(pack=set(), cruft=set(), promisor=set()); pd = R + '/.git/objects/pack'
    for f in sorted(os.listdir(pd)):
        if not f.endswith('.idx'): continue
        b = pd + '/' + f[:-4]; kind = 'cruft' if os.path.exists(b + '.mtimes') else 'promisor' if os.path.exists(b + '.promisor') else 'pack'
        if run(G, 'verify-pack', b + '.idx', cwd=R).returncode: s['bad pack'] = f
        s[kind].update(l.split()[1].decode() for l in run(G, 'show-index', cwd=R, inp=open(b + '.idx', 'rb').read()).stdout.splitlines()); s.setdefault('packs', []).append(kind)
    s['packs'] = sorted(s.get('packs', [])); s['loose'] = set(a + b for a in os.listdir(R + '/.git/objects') if len(a) == 2 for b in os.listdir(R + '/.git/objects/' + a))
    for root, _, files in os.walk(R + '/.git'):
        for f in files:
            p = os.path.relpath(os.path.join(root, f), R + '/.git')
            if p.startswith('objects/pack/pack-'): continue
            if 'logs/' in p or p.startswith('refs/') or f in ('packed-refs', 'HEAD', 'index') or f.endswith('.lock') or f.startswith('tmp_') or f == 'gc.pid': s[p] = open(os.path.join(root, f), 'rb').read(); s[p] = s[p].replace(b' +0000\n', b' +0000\t\n') if 'logs/' in p else s[p]
    x = {'GIT_NO_LAZY_FETCH': '1'}; f = run(G, 'fsck', cwd=R, extra=x); s['fsck'] = (f.returncode, sorted(l for l in f.stderr.splitlines() if b'dangling' not in l and b'notice' not in l)[:5])
    w = run(G, 'rev-list', '--objects', '--all', '--reflog', '--indexed-objects', '--missing=print', cwd=R, extra=x); s['walk'] = w.returncode
    s['reach'] = set(l.split()[0] for l in w.stdout.decode().splitlines() if l[0] != '?'); f = run(G, 'rev-list', '--objects', '--all', '--indexed-objects', '--missing=print', cwd=R, extra=x); s['firm'] = set(l.split()[0] for l in f.stdout.decode().splitlines() if l[0] != '?'); s['missing'] = set(l[1:] for l in w.stdout.decode().splitlines() if l[0] == '?')
    return s
n = 0; t0 = time.time(); bad = []; tot = dict(pack=0, cruft=0, promisor=0, saved=0, dropped=0, fellback=0, realfail=0)
mark = d + '/mark'; W0 = d + '/orig'; open(W0, 'w').write('#!/bin/sh\n[ "$1" = gc ] && echo x >> %s\nexec %s "$@"\n' % (mark, G)); os.chmod(W0, 0o755)
while time.time() - t0 < secs and not bad:
    n += 1; W = d + '/w'; shutil.rmtree(W, ignore_errors=True); os.mkdir(W); build(W); A, B = d + '/A', d + '/B'
    for x in (A, B): shutil.rmtree(x, ignore_errors=True)
    old = state(W + '/r'); before = set(run(G, 'cat-file', '--batch-all-objects', '--batch-check=%(objectname)', cwd=W + '/r', extra={'GIT_NO_LAZY_FETCH': '1'}).stdout.decode().split())
    os.rename(W, A); shutil.copytree(A, B, symlinks=True); shutil.rmtree(d + '/C', ignore_errors=True); shutil.copytree(A, d + '/C', symlinks=True); st = {}
    for P, prog in ((A, G), (B, O)):
        os.rename(P, W); p = run(prog, 'gc', cwd=W + '/r', extra={'BLOOD_GIT_ORIGINAL': W0, 'GIT_NO_LAZY_FETCH': '1'} if prog == O else {}); s = state(W + '/r'); s['rc'] = p.returncode; s['err'] = [l for l in p.stderr.splitlines()][:4]; st[prog] = s; os.rename(W, P)
    a, b = st[G], st[O]
    if os.path.exists(mark): os.unlink(mark); tot['fellback'] += 1
    all_b = b['pack'] | b['cruft'] | b['promisor'] | b['loose']
    if (old['firm'] & before) - all_b: bad.append(('reachable object lost', len((old['firm'] & before) - all_b)))
    if a['rc']:                                                    # nothing to compare with: ours only has to be sound
        tot['realfail'] += 1; tot['git lost a ref or index object'] = tot.get('git lost a ref or index object', 0) + bool((old['firm'] & before) - (a['pack'] | a['cruft'] | a['promisor'] | a['loose']))
        if b['rc'] or b['loose'] or 'bad pack' in b or b['missing'] - old['missing'] or b['walk'] != old['walk']: bad.append(('unsound where git fails', b['rc'], b['walk'], old['walk']))
        continue
    if a['loose'] - b['pack']: bad.append(('git kept it loose, we did not keep it', sorted(a['loose'] - b['pack'])))
    saved = b['pack'] - a['pack']
    if saved - old['reach']: bad.append(('kept without a reason', len(saved)))
    if a['pack'] - b['pack']: bad.append(('not in our pack', len(a['pack'] - b['pack'])))
    if a['promisor'] != b['promisor']: bad.append(('promisor pack', len(a['promisor'] - b['promisor']), len(b['promisor'] - a['promisor'])))
    if a['cruft'] - saved != b['cruft']: bad.append(('cruft', len(a['cruft'] - saved - b['cruft']), len(b['cruft'] - a['cruft'])))
    if b['missing'] - old['missing']: bad.append(('newly missing', len(b['missing'] - old['missing'])))
    if (b['pack'] | b['cruft'] | b['promisor'] | b['loose']) - before: bad.append(('something was fetched',))
    for k in sorted(set(a) | set(b)):
        if k in ('pack', 'cruft', 'promisor', 'reach', 'firm', 'missing', 'packs', 'loose', 'fsck', 'walk') or a.get(k) == b.get(k): continue
        bad.append((k, str(a.get(k))[:200], str(b.get(k))[:200]))
    if b['loose'] or b['fsck'][0] > a['fsck'][0] or b['walk'] > a['walk']: bad.append(('left behind or damaged', len(b['loose']), a['fsck'], b['fsck'], a['walk'], b['walk']))
    for k in ('pack', 'cruft', 'promisor'): tot[k] += len(b[k])
    tot['saved'] += len(saved - a['cruft']); tot['dropped'] += len(before - b['pack'] - b['cruft'] - b['promisor'])
if not bad: shutil.rmtree(d)
print('seed', seed, 'repos', n, tot, 'bad', str(bad[:4])[:700], d if bad else '')
