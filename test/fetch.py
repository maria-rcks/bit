"""fetch: ours against git's, over HTTP from git's own http-backend. A server's repository changes at random, then two copies of one clone fetch the same
way, one with each program, and everything in them is compared. Args: [NEW] [SECONDS] [SEED]. ONLY=N replays one case. In half of the worlds clocks are wrong: a commit can be older than what it is built on."""
import concurrent.futures as cf, os, random, shutil, subprocess, sys, tempfile, time
here = os.path.dirname(os.path.abspath(__file__)); G = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); G = G if os.path.exists(G) else '/usr/bin/git'; O = os.path.abspath(sys.argv[1])
LONG = float(sys.argv[2]) if len(sys.argv) > 2 else 50; SEED = int(sys.argv[3]) if len(sys.argv) > 3 else random.randrange(10**6); ONLY = os.environ.get('ONLY')
d = tempfile.mkdtemp(prefix='fetch-', dir='/dev/shm'); os.mkdir(d + '/home'); os.mkdir(d + '/srv'); open(d + '/orig', 'w').write('#!/bin/sh\necho "$1" >> "$HANDOFF"\nexec %s "$@"\n' % G); os.chmod(d + '/orig', 0o755)
env = {'PATH': '/usr/bin:/bin', 'HOME': d + '/home', 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_ORIGINAL': d + '/orig', 'GIT_TERMINAL_PROMPT': '0', **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'))}}
def run(exe, *a, cwd=d, **more): return subprocess.run([exe, *a], cwd=cwd, env={**env, **({} if a[0] in ('fetch', 'clone') else {'GIT_NO_LAZY_FETCH': '1'}), **more}, capture_output=True, text=True, errors='replace', timeout=60)
def git(*a, cwd, ok=False, **more): p = run(G, *a, cwd=cwd, **more); assert ok or p.returncode == 0, (a, p.stderr); return p.stdout.strip()
class World:
    def __init__(w, k): w.r = random.Random(SEED * 1000003 + k); w.k = k; w.clock = 1700000000; w.skew = w.r.random() < .5; w.srv = f'{d}/srv/{k}'; os.mkdir(w.srv); w.g('init', '-q', '-b', 'main'); w.g('config', 'uploadpack.allowFilter', 'true'); w.g('config', 'uploadpack.allowAnySHA1InWant', 'true'); w.g('config', 'gc.auto', '0')
    def g(w, *a, cwd=None, ok=False): w.clock += w.r.randrange(1, 90); t = '%d +0100' % (w.clock + (w.r.choice([0, 0, 0, -40, -900, -90000, 5000]) if w.skew else 0)); return git(*a, cwd=cwd or w.srv, ok=ok, GIT_AUTHOR_DATE=t, GIT_COMMITTER_DATE=t)
    def commit(w, at=None):
        r = w.r; at = at or w.srv
        for _ in range(r.randrange(1, 4)):
            p = at + '/' + r.choice(['a', 'b/c', 'b/d', 'long/way/down']) + str(r.randrange(6)); os.makedirs(os.path.dirname(p), exist_ok=True); old = open(p).read() if os.path.exists(p) and r.random() < .7 else ''
            open(p, 'w').write(old + ''.join('%d\n' % r.getrandbits(r.choice([3, 60])) for _ in range(r.randrange(1, 60))))
        w.g('add', '-A', cwd=at); w.g('commit', '-qm', 'c%d' % w.clock, '--allow-empty', cwd=at)
    def grow(w, n):
        r = w.r
        for _ in range(n):
            x = r.random(); heads = w.g('for-each-ref', '--format=%(refname:short)', 'refs/heads').split(); cur = w.g('branch', '--show-current')
            if x < .55 or not heads: [w.commit() for _ in range(r.choice([1, 1, 2, 8]))]
            elif x < .65: w.g('checkout', '-q', '-f', r.choice(heads))
            elif x < .75: w.g('checkout', '-q', '-f', '-b', r.choice(['f/', 'g/', '']) + 'b%d' % w.clock)
            elif x < .8: w.g('merge', '-q', '-X', 'ours', '-m', 'm', r.choice(heads), ok=True); w.g('reset', '-q', '--hard', ok=True)
            elif x < .9: w.g('tag', *(['-am', 'note'] if r.random() < .6 else []), 'v%d' % w.clock, *(r.sample(heads, 1)))
            elif x < .94 and w.g('rev-list', '--count', '-3', 'HEAD') == '3': w.g('reset', '-q', '--hard', 'HEAD~%d' % r.randrange(1, 3)); w.commit()
            elif x < .97 and len(heads) > 1: b = r.choice([h for h in heads if h != cur] or [None]); b and b != 'main' and w.g('branch', '-qD', b)
            else: w.g('update-ref', 'refs/pull/%d/head' % r.randrange(9), 'HEAD')
        if r.random() < .2: w.g('gc', '-q')
def snap(w):
    out = {}
    for p, ds, fs in os.walk(w + '/.git'):
        for f in fs:
            q = p + '/' + f; n = q[len(w):]
            if '/objects/' in n and not n.endswith('.keep') or n == '/.git/index': continue
            out[n] = oct(os.stat(q).st_mode), open(q, errors='replace').read()
        out[p[len(w):] + '/'] = '' if '/objects/' not in p + '/' else out.get('')
    out['objects'] = sorted(git('cat-file', '--batch-all-objects', '--batch-check', cwd=w).split('\n')); out['loose'] = sorted(l for l in git('count-objects', '-v', cwd=w).split('\n') if l.split(':')[0] in ('count', 'packs', 'garbage'))
    out['packs'] = sorted((f.rsplit('.')[-1] if '.' in f else f[:8], oct(os.stat(w + '/.git/objects/pack/' + f).st_mode)) for f in os.listdir(w + '/.git/objects/pack')); out['log'] = git('log', '--all', '--format=%H %P', cwd=w, ok=True)
    f = run(G, 'fsck', '--full', '--connectivity-only', cwd=w); out['fsck'] = f.returncode, sorted(f.stdout.split('\n')), f.stderr[-300:]
    return out
def form(w, url, c):
    r = w.r; heads = w.g('for-each-ref', '--format=%(refname:short)', 'refs/heads').split(); tags = w.g('tag').split(); sha = w.g('rev-parse', r.choice(['HEAD', 'HEAD', 'main', 'main~1']), ok=True).split('\n')[-1]; b = r.choice(heads)
    o = [x for x, p in (('-q', .4), ('--no-tags', .25), ('--tags', .07), ('--prune', .2), ('--force', .07), ('--no-write-fetch-head', .07), ('--no-auto-gc', .1), ('--no-recurse-submodules', .1), ('--quiet', .02)) if r.random() < p]
    if r.random() < .25: o += [r.choice(['--depth=1', '--depth=2', '--depth=5', '--deepen=2'])]
    elif os.path.exists(c + '/.git/shallow') and r.random() < .15: o += ['--unshallow']
    spec = lambda: r.choice([b, b, b, 'main', 'refs/heads/' + b, f'{b}:refs/remotes/origin/{b}', f'+refs/heads/{b}:refs/remotes/origin/{b}', '+refs/heads/*:refs/remotes/origin/*', f'refs/heads/{b}:refs/x/{r.randrange(3)}', sha, sha, f'{b}:new{r.randrange(3)}', 'refs/pull/%d/head' % r.randrange(9), 'HEAD', 'nope', *(['refs/tags/%s:refs/tags/%s' % (t, t) for t in tags[:1]]), *tags[:1], f'+{sha}:refs/x/s', 'refs/pull/*/head:refs/remotes/origin/pr/*'])
    x = r.random(); a = [] if x < .3 else ['origin'] if x < .45 else ['origin', *(spec() for _ in range(r.choice([1, 1, 2, 3])))] if x < .75 else [url, *(spec() for _ in range(r.choice([0, 1, 1, 2])))]
    return [*o, *a] if r.random() < .8 else [*a, *o]
def case(k):
    w = World(k); r = w.r; w.commit(); w.grow(r.choice([2, 6, 15, 40])); url = f'http://127.0.0.1:{port}/{k}'; c = f'{d}/c{k}'
    o = r.choice([[], [], [], ['--depth', '1'], ['--depth', '3', '--no-single-branch'], ['--single-branch'], ['--no-tags'], ['--filter=blob:none', '--no-checkout'], ['--filter=blob:none', '--no-checkout', '--depth', '2']]); git('clone', '-q', *o, url, c, cwd=d); git('config', 'gc.auto', '0', cwd=c)
    for key, v, p in (('fetch.prune', 'true', .1), ('fetch.unpackLimit', '3', .2), ('remote.origin.tagOpt', '--no-tags', .05), ('core.abbrev', '9', .05), ('core.logAllRefUpdates', 'false', .04), ('remote.origin.prune', 'true', .05), ('url.%s.insteadOf' % url.rsplit('/', 1)[0], 'x:', .1)):
        if r.random() < p: git('config', key, v, cwd=c)
    if r.random() < .1: git('config', '--add', 'remote.origin.fetch', '+refs/pull/*/head:refs/remotes/origin/pr/*', cwd=c)
    out = []
    for step in range(r.choice([1, 2, 3])):
        w.grow(r.choice([0, 1, 3, 10, 40]))
        if r.random() < .3 and '--filter=blob:none' not in o: w.commit(c)
        if r.random() < .15: w.g('checkout', '-q', *(['--detach'] if r.random() < .5 else ['-B', 'side']), cwd=c, ok=True)
        if r.random() < .1: git('pack-refs', '--all', cwd=c)
        a = form(w, url, c); got = []; t = '%d +0100' % w.clock; sub = r.random() < .1 and os.path.isdir(c + '/b')
        for n, exe in (('r', G), ('o', O)):
            at = f'{d}/{k}{n}/w'; os.makedirs(os.path.dirname(at), exist_ok=True); os.path.exists(at) and os.rename(at, at + str(step)); subprocess.run(['cp', '-a', c, at], check=True)
            p = run(exe, 'fetch', *a, cwd=at + ('/b' if sub else ''), HANDOFF=f'{d}/{k}.{step}{n}', GIT_COMMITTER_DATE=t); got.append((p.returncode, p.stdout, p.stderr, snap(at)))
        x, y = got
        if os.environ.get('KEEP') and any(x[i] != y[i] for i in range(4)): shutil.copytree(c, f"{os.environ['KEEP']}/{k}.{step}", symlinks=True); shutil.copytree(w.srv, f"{os.environ['KEEP']}/{k}.{step}.srv", symlinks=True); open(f"{os.environ['KEEP']}/{k}.{step}.args", 'w').write(' '.join(a))
        # In a partial clone git gets the bases of deltas from the server one by one; ours has no use for them.
        if '--filter=blob:none' in o: [(z.update(objects=[l for l in z['objects'] if ' blob ' not in l]), z.pop('packs'), z.pop('loose'), z.pop('fsck')) for z in (x[3], y[3])]
        hand = os.path.exists(f'{d}/{k}.{step}o') and 'fetch' in open(f'{d}/{k}.{step}o').read().split(); why = [(n, str(x[i])[-700:], str(y[i])[-700:]) for i, n in enumerate(('status', 'out', 'says')) if x[i] != y[i]]
        why += [(q, str(x[3].get(q))[-500:], str(y[3].get(q))[-500:]) for q in sorted({**x[3], **y[3]}) if x[3].get(q) != y[3].get(q) and not (q.endswith('.promisor'))][:4]; other = {q[0] for q in why} <= {'loose', 'packs'}; out.append(((k, step, o, a, why) if why and not other else None, hand, a, x[0], bool(why) and other))
        shutil.rmtree(c); os.rename(f'{d}/{k}r/w', c)
    for x in (c, w.srv, f'{d}/{k}r', f'{d}/{k}o'): shutil.rmtree(x, ignore_errors=True)
    return out
p = subprocess.Popen([sys.executable, '-I', here + '/https_server.py', d + '/srv', '--git', G], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True); port = p.stdout.readline().strip()
end = time.time() + LONG; res = []; errors = []; J = int(os.environ.get('JOBS', os.cpu_count()))
def loop(j):
    k = int(ONLY) if ONLY else j
    while time.time() < end:
        try: res.extend(case(k))
        except Exception as e: errors.append((k, repr(e)[:400]))
        if ONLY: return
        k += J
with cf.ThreadPoolExecutor(1 if ONLY else J) as pool: list(pool.map(loop, range(1 if ONLY else J)))
p.kill(); bad = [x[0] for x in res if x[0]]
for b in bad[:int(os.environ.get('SHOW', 6))]: print('DIFF', str(b)[:2600], '\n')
for e in errors[:3]: print('ERROR', e)
if os.environ.get('HANDED'): print('\n'.join(sorted(' '.join(x[2])[:150] + '  [%d]' % x[3] for x in res if x[1])[:120]))
print(f'same: seed {SEED}, {len(res)} fetches, {len(bad)} differences, {len(errors)} broken cases; {sum(x[1] for x in res)} left to the original, {sum(x[3] != 0 for x in res)} that git refuses, {sum(x[4] for x in res)} with the same objects stored in another way, because the server sent more or fewer of them again'); shutil.rmtree(d)
