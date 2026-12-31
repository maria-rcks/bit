"""pull: ours against git's, over HTTP from git's own http-backend. A server's repository and a clone change at random, then two copies of the clone pull the same way, one with each
program, and everything in them is compared: refs, logs, index, files, words. Objects that nothing refers to don't count: before a merge git stores a copy of uncommitted changes, ours doesn't. Args: NEW [SECONDS] [SEED]. HERE=1 is another test: pulls, fetches and pushes that need no server. So is AFTER=200: a switch while the clean-up after a pull still runs, that many times. ONLY=N replays one case, HANDED=1 lists what the original did. In half of the worlds clocks are wrong: a commit can be older than what it is built on."""
import collections, concurrent.futures as cf, os, random, re, shutil, subprocess, sys, tempfile, time
here = os.path.dirname(os.path.abspath(__file__)); G = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); G = G if os.path.exists(G) else '/usr/bin/git'; O = os.path.abspath(sys.argv[1])
LONG = float(sys.argv[2]) if len(sys.argv) > 2 else 50; SEED = int(sys.argv[3]) if len(sys.argv) > 3 else random.randrange(10**6); ONLY = os.environ.get('ONLY')
d = tempfile.mkdtemp(prefix='pull-', dir='/dev/shm'); os.mkdir(d + '/home'); os.mkdir(d + '/srv'); open(d + '/orig', 'w').write('#!/bin/sh\necho "$1" >> "$HANDOFF"\nexec %s "$@"\n' % G); os.chmod(d + '/orig', 0o755)
env = {'PATH': '/usr/bin:/bin', 'HOME': d + '/home', 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_ORIGINAL': d + '/orig', 'GIT_TERMINAL_PROMPT': '0', 'GIT_EDITOR': 'true', **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'))}}
def run(exe, *a, cwd=d, **more): return subprocess.run([exe, *a], cwd=cwd, env={**env, **more}, capture_output=True, text=True, errors='replace', timeout=60)
def git(*a, cwd, ok=False, **more): p = run(G, *a, cwd=cwd, **more); assert ok or p.returncode == 0, (a, p.stderr); return p.stdout.strip()
class World:
    def __init__(w, k): w.r = random.Random(SEED * 1000003 + k); w.clock = 1700000000; w.skew = w.r.random() < .5; w.srv = f'{d}/srv/{k}'; os.mkdir(w.srv); w.g('init', '-q', '-b', 'main'); w.g('config', 'uploadpack.allowAnySHA1InWant', 'true'); w.g('config', 'uploadpack.allowFilter', 'true')
    def g(w, *a, cwd=None, ok=False): w.clock += w.r.randrange(1, 90); t = '%d +0100' % (w.clock + (w.r.choice([0, 0, 0, -40, -900, -90000, 5000]) if w.skew else 0)); return git(*a, cwd=cwd or w.srv, ok=ok, GIT_AUTHOR_DATE=t, GIT_COMMITTER_DATE=t)
    def edit(w, at, who):
        r = w.r; p = at + '/' + r.choice(['a', 'b/c', 'b/d', 'deep/er/x', who]) + str(r.randrange(4)); os.makedirs(os.path.dirname(p), exist_ok=True); l = open(p).read().split('\n') if os.path.exists(p) else [str(i) for i in range(r.randrange(1, 40))]
        for _ in range(r.randrange(1, 3)): l[r.randrange(len(l))] = '%s %d' % (who, r.getrandbits(20))
        open(p, 'w').write('\n'.join(l))
    def commit(w, at=None, who='server'):
        at = at or w.srv; [w.edit(at, who) for _ in range(w.r.randrange(1, 4))]
        if w.r.random() < .1: l = w.g('ls-files', cwd=at).split('\n'); len(l) > 3 and w.g('rm', '-qf', '--', w.r.choice(l), cwd=at, ok=True)
        w.g('add', '-A', cwd=at); w.g('commit', '-qm', '%s %d' % (who, w.clock), '--allow-empty', cwd=at)
    def grow(w, n):
        for _ in range(n):
            x = w.r.random()
            if x < .75: w.commit()
            elif x < .85: w.g('branch', '-f', w.r.choice(['one', 'two/x']), 'HEAD~%d' % w.r.randrange(2), ok=True)
            elif x < .92: w.g('tag', *(['-am', 'note'] if w.r.random() < .5 else []), 'v%d' % w.clock)
            elif w.g('rev-list', '--count', '-3', 'HEAD') == '3': w.g('reset', '-q', '--hard', 'HEAD~%d' % w.r.randrange(1, 3)); w.commit()
def snap(w):
    out = {}
    for p, ds, fs in os.walk(w):
        for f in fs:
            q = p + '/' + f; n = q[len(w):]
            if '/.git/objects/' in n or n == '/.git/index': continue
            t = open(q, errors='replace').read(); out[n] = oct(os.stat(q).st_mode), t
        if '/.git/objects' not in p: out[p[len(w):] + '/'] = ''
    out['index'] = git('ls-files', '-s', cwd=w); out['status'] = git('status', '--porcelain', '-b', cwd=w, ok=True); out['log'] = git('log', '--all', '--format=%H %P %ct %s%n%b', cwd=w, ok=True); f = run(G, 'fsck', '--connectivity-only', cwd=w); out['fsck'] = f.returncode, sorted(l for l in f.stdout.split('\n') if not l.startswith('dangling')), f.stderr[-300:]; return out
def form(w, url):
    r = w.r; o = [x for x, p in (('-q', .4), ('--no-tags', .06), ('--prune', .06), ('--no-edit', .1), ('--no-stat', .05), ('--autostash', .06), ('--no-autostash', .03), ('--depth=3', .03), ('--tags', .03)) if r.random() < p]
    x = r.random(); o += ['--rebase'] if x < .4 else ['--ff-only'] if x < .52 else [r.choice(['--no-rebase', '--ff', '--no-ff', '--rebase=false', '-r'])] if x < .65 else []
    x = r.random(); a = [] if x < .55 else ['origin'] if x < .6 else ['origin', r.choice(['main', 'main', 'main', 'one', 'HEAD', 'refs/heads/main', 'nope', 'main:refs/x/y', 'two/x'])] if x < .88 else [url, r.choice(['main', 'one', 'HEAD'])] if x < .95 else ['origin', 'main', 'one'] if x < .98 else [url]
    r.shuffle(o); return [*o, *a]
def case(k):
    w = World(k); r = w.r; [w.commit() for _ in range(3)]; w.g('branch', 'one', 'HEAD~1'); w.g('branch', 'two/x'); w.grow(r.choice([1, 4])); url = f'http://127.0.0.1:{port}/{k}'; c = f'{d}/c{k}'; part = r.random() < .35; git('clone', '-q', *(['--filter=blob:none'] if part else []), *r.choice([[], [], [], ['--depth', '2'], ['--single-branch']]), url, c, cwd=d); git('config', 'gc.auto', '0', cwd=c)
    for key, v, p in (('pull.rebase', 'true', .15), ('pull.rebase', 'false', .15), ('pull.ff', 'only', .12), ('pull.ff', 'false', .04), ('branch.main.rebase', 'true', .05), ('rebase.autoStash', 'true', .08), ('fetch.prune', 'true', .08), ('advice.diverging', 'false', .05), ('core.logAllRefUpdates', 'false', .04), ('merge.ff', 'only', .03), ('branch.main.merge', 'refs/heads/gone', .02)):
        if r.random() < p: git('config', key, v, cwd=c)
    out = []
    for step in range(r.choice([1, 2, 3])):
        w.grow(r.choice([0, 1, 1, 3, 8])); x = r.random()
        if x < .3: [w.commit(c, 'mine') for _ in range(r.choice([1, 1, 2]))]
        if r.random() < .2: w.edit(c, r.choice(['mine', 'server'])); r.random() < .4 and w.g('add', '-A', cwd=c)
        if r.random() < .06: w.g('checkout', '-q', *r.choice([['--detach'], ['-B', 'side'], ['one']]), cwd=c, ok=True)
        if r.random() < .05: git('pack-refs', '--all', cwd=c)
        if r.random() < .03: git('reflog', 'expire', '--expire=now', '--all', cwd=c)
        a = form(w, url); y = r.random()
        # From an address, and from a bundle that either of the two made.
        if y < .06: a = [w.srv] + r.choice([[], ['main'], ['--no-rebase']])
        elif y < .2:
            b = f'{d}/{k}.{step}.bundle'; run(r.choice([G, O]), 'bundle', 'create', '-q', b, *r.choice([['--all'], ['main'], ['--all', '^main~2'], ['main~1..main', '--tags'], ['HEAD', 'main'], ['HEAD'], ['--branches']]), cwd=w.srv)
            if os.path.exists(b): a = [b] + r.choice([[], ['main'], ['main'], ['--rebase', 'main'], ['+refs/heads/*:refs/remotes/b/*'], ['--ff-only', 'main']])
        got = []; t = '%d +0100' % w.clock; sub = r.random() < .1 and os.path.isdir(c + '/b')
        for n, exe in (('r', G), ('o', O)):
            at = f'{d}/{k}{n}/w'; os.makedirs(os.path.dirname(at), exist_ok=True); os.path.exists(at) and os.rename(at, at + str(step)); subprocess.run(['cp', '-a', c, at], check=True); p = run(exe, 'pull', *a, cwd=at + ('/b' if sub else ''), HANDOFF=f'{d}/{k}.{step}{n}', GIT_COMMITTER_DATE=t, GIT_AUTHOR_DATE=t); got.append((p.returncode, p.stdout, p.stderr, snap(at)))
        x, y = got
        if os.environ.get('KEEP') and x[3]['fsck'] != y[3]['fsck']: [shutil.copytree(f'{d}/{k}{n}/w', f"{os.environ['KEEP']}/{n}", symlinks=True) for n in 'ro']
        h = f'{d}/{k}.{step}o'; hand = open(h).read().split() if os.path.exists(h) else []; why = [(n, str(x[i])[-700:], str(y[i])[-700:]) for i, n in enumerate(('status', 'out', 'says')) if x[i] != y[i]]; why += [(q, str(x[3].get(q))[-400:], str(y[3].get(q))[-400:]) for q in sorted({**x[3], **y[3]}) if x[3].get(q) != y[3].get(q)][:5]
        out.append(((k, step, a, why) if why else None, [q for q in hand if q in ('pull', 'fetch', 'merge', 'rebase')], a, x[0])); shutil.rmtree(c); os.rename(f'{d}/{k}r/w', c)
        if x[0]: break
    for x in (c, w.srv, f'{d}/{k}r', f'{d}/{k}o'): shutil.rmtree(x, ignore_errors=True)
    return out
def after(rounds):
    """A pull that merges and starts a clean-up in the background, and a switch to another branch while that runs. Whatever the clean-up does,
    there is one merge, on the branch that pulled, and one entry about it in the reflogs. Both programs get the same copy and the same delays."""
    # Dates of today: a clean-up drops old entries from the reflogs, as it should.
    r = random.Random(SEED); srv, c = d + '/srv/far', d + '/near'; at = {f'GIT_{x}_DATE': '%d +0000' % time.time() for x in ('AUTHOR', 'COMMITTER')}
    def save(w, names, text): [(os.makedirs(os.path.dirname(f'{w}/{n}'), exist_ok=True), open(f'{w}/{n}', 'w').write(f'{text} {n} {r.getrandbits(60)}\n')) for n in names]; git('add', '-A', cwd=w); git('commit', '-qm', text, cwd=w, **at)
    os.mkdir(srv); git('init', '-q', '-b', 'main', cwd=srv); save(srv, [f's/{i}' for i in range(40)], 'first'); git('branch', 'side', cwd=srv); git('clone', '-q', srv, c, cwd=d); git('branch', 'side', 'origin/side', cwd=c)
    git('config', 'gc.auto', '0', cwd=c)
    [save(srv, [f's/{r.randrange(40)}', f'far/{k}'], f'far {k}') for k in range(5)]
    # Enough loose objects for a clean-up that takes a while, and of its own accord.
    [save(c, [f'mine/{k}/{i}' for i in range(60)], f'mine {k}') for k in range(30)]
    # Only now, or the commits above would have been cleaned up already.
    for k, v in (('gc.auto', '1'), ('gc.autoDetach', 'true'), ('pull.rebase', 'false')): git('config', k, v, cwd=c)
    old = {n: git('rev-parse', n, cwd=c) for n in ('main', 'side')}; far = git('rev-parse', 'main', cwd=srv); loose = lambda w: sum(len(fs) for p, _, fs in os.walk(w + '/.git/objects') if len(os.path.basename(p)) == 2)
    def one(k, name, exe, wait, how):
        w = f'{d}/after-{k}{name}'; subprocess.run(['cp', '-a', c, w], check=True); lock = w + '/.git/gc.pid'; hand = w + '.hand'; before = loose(w); wrong = []; seen = {'back': False, 'switch': False, 'who': ''}
        def look(key):
            try: t = open(lock).read(); seen[key] = True; seen['who'] = seen['who'] or open(f'/proc/{t.split()[0]}/cmdline').read().replace('\0', ' ')[:80]
            except (OSError, IndexError): pass
        x = run(exe, 'pull', cwd=w, HANDOFF=hand, **at); end = time.time() + wait; look('back')
        while time.time() < end: look('back'); time.sleep(.0005)
        look('switch'); y = run(exe, *how, cwd=w, HANDOFF=hand, **at); stop = time.time() + 60
        # The lock may not be there yet, so the work itself has to be done as well.
        while time.time() < stop and (os.path.exists(lock) or loose(w) > before // 2): look('back'); time.sleep(.002)
        for _ in range(50): time.sleep(.002); look('late')
        if x.returncode or y.returncode: wrong.append(('status', x.returncode, x.stderr[-300:], y.returncode, y.stderr[-300:]))
        if git('rev-parse', 'side', cwd=w) != old['side']: wrong.append(('side moved', git('log', '--oneline', '-3', 'side', cwd=w)))
        if git('rev-list', '--merges', '--count', '--all', cwd=w) != '1' or git('rev-parse', 'main^1', 'main^2', cwd=w).split() != [old['main'], far]: wrong.append(('merges', git('log', '--oneline', '--graph', '-6', '--all', cwd=w)))
        logs = {n: [l.split('\t', 1)[1].strip() for l in open(f'{w}/.git/logs/{n}')] for n in ('HEAD', 'refs/heads/main', 'refs/heads/side')}; pulls = {n: sum(l.startswith('pull') for l in t) for n, t in logs.items()}
        if list(pulls.values()) != [1, 1, 0]: wrong.append(('reflogs', logs))
        if git('symbolic-ref', 'HEAD', cwd=w) != 'refs/heads/side' or git('status', '--porcelain', cwd=w): wrong.append(('head', git('status', '-sb', cwd=w)))
        f = run(G, 'fsck', '--full', cwd=w); f.returncode and wrong.append(('fsck', f.stderr[-300:])); left = loose(w)
        if os.path.exists(lock) or left > before // 2: wrong.append(('no clean-up', before, left, os.path.exists(lock)))
        if os.path.exists(hand): wrong.append(('left to the original', open(hand).read().split()))
        shutil.rmtree(w); return wrong, seen, (x.stdout, logs)
    def both(k):
        q = random.Random(SEED * 1000 + k); wait = q.choice([0, 0, q.uniform(0, .02), q.uniform(0, .1), q.uniform(0, .5)]); how = q.choice([['switch', 'side'], ['checkout', 'side'], ['checkout', '-q', 'side']]); got = [one(k, n, exe, wait, how) for n, exe in (('r', G), ('o', O))]
        if got[0][2] != got[1][2]: got[1][0].append(('unlike git', got[0][2], got[1][2]))
        return got
    with cf.ThreadPoolExecutor(int(os.environ.get('JOBS', 2))) as pool: all_ = list(pool.map(both, range(rounds)))
    for i, name in enumerate(('git', 'ours')):
        t = [x[i] for x in all_]; bad = [x[0] for x in t if x[0]]; [print('WRONG', name, str(b)[:1500]) for b in bad[:4]]
        print(f"after a pull, {name}: {rounds} rounds, {len(bad)} wrong; the clean-up was at work after the pull had ended in {sum(x[1]['back'] for x in t)}, and still at the switch in {sum(x[1]['switch'] for x in t)}; seen as: {collections.Counter(x[1]['who'] for x in t).most_common(3)}")
def alone():
    """Pulls, fetches and pushes that need no server: from this very repository, into a branch without a commit, with no branch or no remote, and in the
    middle of a merge. Each call gets a fresh copy, and output, refs, reflogs, FETCH_HEAD, index and files have to be git's."""
    b = d + '/base'; os.makedirs(b); at_ = {f'GIT_{x}_DATE': '1700000000 +0000' for x in ('AUTHOR', 'COMMITTER')}; S = lambda t, cwd: subprocess.run(['sh', '-ec', t], cwd=cwd, env={**env, **at_, 'PATH': os.path.dirname(G) + ':/usr/bin:/bin'}, check=True, capture_output=True)
    S("""git init -q -b main r; cd r; seq 9 >f; mkdir d; echo 2 >d/g; git add .; git commit -qm 1; git tag v1; git branch x; git checkout -q -b w; echo w >w; git add .; git commit -qm w; git checkout -q main
        sed -i 2s/.*/m/ f; git commit -qam 2; git branch ff; sed -i 5s/.*/x/ f; git commit -qam 3; cd ..; git init -q -b main e; git clone -q e ec; git clone -q r c; git clone -q --mirror r m; git init -q -b main n; git init -q -b main nx; echo q >nx/f""", b)
    cut = 'git checkout -q --detach'; nob = 'git checkout -q -b nob'; w = 'git checkout -q w'; ww = w + '; sed -i 2s/.*/ww/ f; git commit -qam ww'; torn = 'git checkout -q -b conf HEAD~1; echo z >f; git commit -qam z; git merge main || true'
    T = [('r', w + p, c) for p in ('', '; git checkout -q ff', '; echo q >>f', '; echo q >>f; git add f', '; sed -i 2s/.*/ww/ f; git commit -qam ww', '; git config pull.rebase true') for c in ('pull --rebase . main', 'pull . main', 'pull --no-rebase --no-edit . main', 'pull --ff-only . main', 'pull -q --rebase . main')]
    T += [('r', f'{ww}; git pull -q {how} . main || true', c) for how in ('--rebase', '--no-rebase') for c in ('pull --rebase . main', 'pull . main', 'pull')]
    T += [('r', w + '; git branch -q -u main; git config pull.' + v, c) for v in ('x y', 'rebase true', 'rebase false', 'ff only') for c in ('pull --no-edit', 'pull --rebase', 'fetch', 'fetch -q')]
    T += [('r', w, c) for c in ('pull .', 'pull --rebase . nope', 'pull --rebase . main:new', 'pull --rebase ../r main', 'pull --rebase ./ main', 'pull --rebase . main x', 'fetch .', 'fetch . main', 'fetch . main:new', 'fetch . main:x', 'fetch . w:main', 'fetch . +w:main', 'fetch . x:w', 'fetch', 'fetch --all', 'ls-remote .', 'ls-remote . main',
        'push . HEAD:refs/heads/kept', 'push -q . main~1:refs/heads/k2 HEAD:refs/tags/t9', 'push . :x', 'push . main:w', 'push . w:main', 'push . v1:refs/remotes/origin/x', 'push --force . w:main', 'push')] + [('r', w + '; cd d', c) for c in ('pull --rebase . main', 'fetch ../r main', 'fetch ../../r main', 'ls-remote ../r', 'push ../r w:refs/heads/z')]
    T += [('c', p, f'pull{" " if c else ""}{c}') for p in (cut, nob) for c in ('', 'origin', '--rebase origin', 'origin main', '--rebase origin main', '--ff-only', '-q origin', '-q', '.', '. main', '../r')]
    T += [('c', f'{torn}; {x}', c) for x in ('true', 'git add f', 'git config advice.resolveConflict false') for c in ('pull ../r main', 'pull', 'pull --rebase ../r main')]
    T += [('c', cut + '; git reset -q --hard HEAD~1; echo 7 >z; git add z; git commit -qm z', c) for c in ('pull --rebase origin main', 'pull --no-rebase --no-edit origin main')] + [('c', nob + '; git remote add two ../r', c) for c in ('pull two', 'pull', 'fetch')] + [('c', 'git remote remove origin', c) for c in ('pull', 'fetch', 'fetch --prune', 'push')]
    T += [(n, p, c) for n in ('n', 'nx') for p in ('true', 'git remote add origin ../r', 'git config branch.main.remote origin; git config branch.main.merge refs/heads/main; git remote add origin ../r') for c in ('pull', 'pull origin main', 'pull origin', 'pull --rebase origin main', 'pull ../r main', 'pull -q ../r', 'pull --ff-only ../r main', 'pull --no-ff ../r main', 'pull ../r main x', 'pull origin main:foo')]
    T += [('n', 'git fetch -q ../r main:zz', 'merge zz'), ('n', 'echo q >n; git add n', 'pull --rebase ../r main'), ('n', 'mkdir f; echo 2 >f/i', 'pull ../r main')]
    T += [('ec', p, c) for p in ('true', 'git -C ../e commit -q --allow-empty -m x') for c in ('pull', 'pull -q', 'pull --rebase', 'pull origin', 'pull origin main', 'fetch')] + [('m', p, c) for p in ('true', 'git -C ../r commit -q --allow-empty -m x; git -C ../r branch -D x') for c in ('fetch', 'fetch -q', 'fetch --prune', 'remote update')]
    def one(x):
        k, (n, before, call) = x; got = []
        for name, exe in (('r', G), ('o', O)):
            top = f'{d}/alone-{k}{name}'; hand = top + '.hand'; subprocess.run(['cp', '-a', b, top], check=True); at = f'{top}/{n}'; S(f'git update-index -q --refresh || true; {before}', at); at += '/d' if before.endswith('cd d') else ''
            p = run(exe, *call.split(), cwd=at, HANDOFF=hand, **at_); t = lambda b: b.replace(top, 'T').replace('\r', '\n'); g = lambda *a: t(run(G, *a, cwd=f'{top}/{n}').stdout); q = f'{top}/{n}' + ('' if n == 'm' else '/.git')
            files = {f: t(open(f'{q}/{f}').read()) for f in ('FETCH_HEAD', 'ORIG_HEAD', 'config', 'HEAD', 'logs/HEAD') if os.path.exists(f'{q}/{f}')}; left = sorted(f for f in os.listdir(q) if re.search('MERGE|rebase|lock', f))
            got.append((p.returncode, t(p.stdout), t(p.stderr), files, left, g('for-each-ref'), g('ls-files', '-s'), n != 'm' and g('status', '--porcelain'), g('fsck', '--no-dangling'))); shutil.rmtree(top)
        return (n, before, call), got[0] == got[1], os.path.exists(hand), [(str(x)[:700], str(y)[:700]) for x, y in zip(*got) if x != y]
    with cf.ThreadPoolExecutor(int(os.environ.get('JOBS', os.cpu_count()))) as pool: res = list(pool.map(one, enumerate(T)))
    for x in [x for x in res if not x[1]][:int(os.environ.get('SHOW', 6))]: print('DIFF', x[0], x[3])
    if os.environ.get('HANDED'): [print('HANDED', x[0]) for x in res if x[2]]
    print(f'without a server: {len(T)} calls, {sum(not x[1] for x in res)} differences, {sum(x[2] for x in res)} left to the original')
if os.environ.get('HERE'): alone(); shutil.rmtree(d); sys.exit()
if os.environ.get('AFTER'): after(int(os.environ['AFTER'])); shutil.rmtree(d); sys.exit()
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
if os.environ.get('HANDED'): print('\n'.join('%5d  %s' % (n, x) for x, n in collections.Counter(' '.join(x[1]) + ' [%d] ' % x[3] + ' '.join(re.sub('http.*', 'URL', q) for q in x[2]) for x in res if x[1]).most_common(50)))
print(f'same: seed {SEED}, {len(res)} pulls, {len(bad)} differences, {len(errors)} broken cases; left to the original: {dict(collections.Counter(" ".join(x[1]) or "nothing" for x in res))}; {sum(x[3] != 0 for x in res)} end with an error'); shutil.rmtree(d)
