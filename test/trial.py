"""A long trial on a real project: made-up agent sessions in a partial clone with many worktrees.

Two copies live side by side. In one every call is real git; in the other each call is real git or
ours, at random. Sessions do the same in both and are compared after every step, while real git packs
and cleans up next to them. Only for a throwaway machine, never for anybody's own clone.

usage: trial.py setup URL FOLDER [WORKTREES]    a mirror, then the two partial clones of it
       trial.py run FOLDER SECONDS [SEED]       SHOW=n for more differences"""
import collections, concurrent.futures as cf, hashlib, os, random, re, shutil, subprocess, sys, threading, time
home = os.path.expanduser('~'); R = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/dist/git')
FRONT = ['-c', 'core.fsmonitor=false', '-c', 'sparse.expectFilesOutsideOfPatterns=false', '-c', 'core.fsync=objects,reference', '-c', 'core.fsyncMethod=fsync']
# ONLY='add write-tree': ours for these commands alone, as in a program that has no others.
ONLY = os.environ.get('ONLY', '').split()
# Recent, or a clean-up would expire the reflogs.
START = int(time.time()) - 86400
# How long a short name is follows the number of objects, which clean-ups change in one copy and not the other.
SHORT = re.compile(rb'\b([0-9a-f]{7})[0-9a-f]{0,33}\b')
OLD = [150 + 90 * k for k in range(12)]  # few enough that sessions meet at the same missing contents
base = {'PATH': '/opt/git-2.47.3/bin:/usr/bin:/bin', 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_EXEC_PATH': '/opt/git-2.47.3/libexec/git-core', 'GIT_TERMINAL_PROMPT': '0', 'GIT_EDITOR': 'true', 'BLOOD_GIT_SLOW': os.environ.get('SLOW', '1'), 'BLOOD_GIT_ORIGINAL': os.path.dirname(os.path.abspath(__file__)) + '/original.sh',
        **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'Agent'), ('EMAIL', 'agent@example.com'))}}
def run(exe, *a, cwd, env={}, inp=None):
    r = subprocess.run([exe, *a], cwd=cwd, env={**base, 'HOME': os.path.dirname(cwd.rstrip('/')) or '/', **env}, input=inp, stdin=None if inp is not None else subprocess.DEVNULL, capture_output=True); return r.returncode, r.stdout, r.stderr

def setup(url, top, count):
    os.makedirs(top); m = top + '/mirror'
    def must(*a, cwd=top):
        r = run(R, *a, cwd=cwd)
        if r[0]: sys.exit(f'{a}: {r[2].decode()[-400:]}')
    must('clone', '-q', '--bare', '--single-branch', url, m)
    for k in ('allowFilter', 'allowAnySHA1InWant'): must('config', 'uploadpack.' + k, 'true', cwd=m)
    def universe(u):
        c = f'{top}/{u}/repo'; os.makedirs(top + '/' + u); must('clone', '-q', '--filter=blob:none', 'file://' + m, c)
        for k, v in (('gc.auto', '0'), ('maintenance.auto', 'false'), ('core.logAllRefUpdates', 'true')): must('config', k, v, cwd=c)
        for i in range(count): must('worktree', 'add', '-q', '-b', f'agent/{i}', f'{top}/{u}/w{i}', f'HEAD~{i % 7}', cwd=c)
    with cf.ThreadPoolExecutor(2) as pool: list(pool.map(universe, ('real', 'mixed')))
    print('files in a worktree:', len(run(R, 'ls-files', cwd=f'{top}/real/w0')[1].splitlines()), '| worktrees:', count)

class Session:
    def __init__(s, top, i, seed):
        s.top, s.i, s.r, s.steps, s.bad, s.n = top, i, random.Random(f'{seed}/{i}'), 0, [], collections.Counter()
        s.w = [f'{top}/{u}/w{i}' for u in ('real', 'mixed')]; s.seed = seed; s.clock = START; s.time = collections.defaultdict(list)
        s.files = [f.decode() for f in run(R, 'ls-files', '-z', cwd=s.w[0])[1].split(b'\0') if f]; s.points, s.lazies, s.touched = [], 0, set()
    def level(s):
        """Brings both copies of this worktree to the same start, whatever an earlier run left."""
        for w in s.w:
            own = run(R, 'rev-parse', '--absolute-git-dir', cwd=w)[1].decode().strip(); common = os.path.dirname(os.path.dirname(own)); at = f'main~{s.i % 7}'
            for f in os.listdir(own): f.endswith('.lock') and os.unlink(f'{own}/{f}')
            for a in (['merge', '--abort'], ['cherry-pick', '--abort'], ['rebase', '--abort'], ['checkout', '-q', '-f', '--detach', at], ['clean', '-fdq']): run(R, *a, cwd=w, env=s.env())
            old = run(R, 'for-each-ref', '--format=delete %(refname)', f'refs/heads/agent/{s.i}', f'refs/heads/agent/{s.i}-*', f'refs/saves/checkpoints/{s.i}/', cwd=w)[1]; run(R, 'update-ref', '--stdin', cwd=w, inp=old)
            for a in (['branch', '--no-track', f'agent/{s.i}', at], ['checkout', '-q', f'agent/{s.i}']):
                r = run(R, *a, cwd=w, env=s.env())
                if r[0]: sys.exit(f'{w} {a}: {r[2]}')
            for f in ('logs/HEAD',): open(f'{own}/{f}', 'w').close()
            open(f'{common}/logs/refs/heads/agent/{s.i}', 'w').close()
        s.files = [f.decode() for f in run(R, 'ls-files', '-z', cwd=s.w[0])[1].split(b'\0') if f]
        s.compare(True)
    def env(s, extra={}): return {'GIT_AUTHOR_DATE': f'{s.clock} +0100', 'GIT_COMMITTER_DATE': f'{s.clock} +0100', **extra}
    def both(s, *a, env=None, front=()):
        """The same call in both copies; answers its output when they agree."""
        s.clock += 1; out = []; ours = s.r.random() < .7 and (not ONLY or a[0] in ONLY)
        for k, w in enumerate(s.w):
            exe = O if k and ours else R; e = {n: v.replace('WT', w) for n, v in s.env(env or {}).items()}
            if exe == O: e['HANDOFF'] = f'{s.top}/hand{s.i}'
            t = time.time(); r = run(exe, *[x.replace('WT', w) for x in front], *a, cwd=w, env=e); name = a[0]; s.time[name, 'ours' if exe == O else 'git' if ours and not k else 'other'].append(time.time() - t)
            out.append((r[0], *(SHORT.sub(rb'\1', re.sub(rb'/(real|mixed)/', b'/U/', x)) for x in r[1:])))
        s.n[a[0]] += 1
        if out[0] != out[1]: s.fail(f'{"ours" if ours else "real"} {" ".join(a)[:150]}: said {out[0]} / {out[1]}')
        return out[0]
    def fail(s, t): s.bad.append(f'DIFF session {s.i} step {s.steps} {t}'[:900]); print(time.strftime('%T'), s.bad[-1], flush=True)
    def edit(s):
        for _ in range(s.r.choice([1, 1, 2, 5, 20])):
            x = s.r.random(); p = s.r.choice(s.files); new = f'{os.path.dirname(p) or "."}/made-{s.r.randrange(10**6)}.ts'; data = f'// {s.r.random()}\n' * s.r.randint(1, 60); s.touched |= {p, os.path.normpath(new)}
            for w in s.w:
                f = f'{w}/{p}'
                try:
                    if x < .5 and os.path.isfile(f) and not os.path.islink(f): open(f, 'a').write(data)
                    elif x < .8: os.makedirs(os.path.dirname(f'{w}/{new}'), exist_ok=True); open(f'{w}/{new}', 'w').write(data)
                    elif x < .9 and os.path.isfile(f): os.unlink(f)
                    elif x < .95 and os.path.isfile(f) and not os.path.islink(f): os.chmod(f, 0o755)
                except OSError: pass
    def checkpoint(s):
        """What a program runs to save a working tree without touching it."""
        for w in s.w: shutil.copyfile(run(R, 'rev-parse', '--path-format=absolute', '--git-path', 'index', cwd=w)[1].decode().strip(), w + '-point')
        g = lambda *a: s.both(*a, env={'GIT_INDEX_FILE': 'WT-point'}, front=['-C', 'WT', *FRONT])
        g('read-tree', '--reset', 'HEAD'); g('add', '-A', '--', '.'); t = g('write-tree')[1].decode().strip()
        c = g('commit-tree', t, '-p', 'HEAD', '-m', f'checkpoint {s.steps}')[1].decode().strip(); ref = f'refs/saves/checkpoints/{s.i}/{s.seed}-{s.steps}'
        if c: g('update-ref', ref, c); s.points.append(ref)
        if len(s.points) > 6: g('update-ref', '-d', s.points.pop(0))
    def lazy(s):
        """A checkpoint of an old commit: most of its contents were never fetched, and write-tree needs some."""
        g = lambda *a: s.both(*a, env={'GIT_INDEX_FILE': 'WT-old'}, front=['-C', 'WT', *FRONT])
        for w in s.w: os.path.exists(w + '-old') and os.unlink(w + '-old')
        g('read-tree', f'main~{s.r.choice(OLD)}'); names = run(R, 'ls-files', '-z', cwd=s.w[0], env={'GIT_INDEX_FILE': s.w[0] + '-old'})[1].decode().split('\0')[:-1]
        for n in s.r.sample(names, 3): g('update-index', '--force-remove', n)
        t = g('write-tree')[1].decode().strip(); s.lazies += 1
        if t: g('update-ref', f'refs/saves/checkpoints/{s.i}/old', g('commit-tree', t, '-m', 'old')[1].decode().strip() or 'none')
    def step(s):
        r = s.r; s.steps += 1; x = r.random(); some = lambda: r.choice(s.files)
        if x < .62: s.edit()
        do = r.choice(['point', 'point', 'point', *(['lazy'] if r.random() < .5 else ['point']), 'commit', 'commit', 'commit', 'part', 'paths', 'amend', 'branch', 'away', 'restore', 'undo', 'staged', 'merge', 'rebase', 'reset', 'look', 'look', 'pick', 'force'])
        if do == 'point': s.checkpoint()
        elif do == 'lazy': s.lazy()
        elif do == 'commit': s.both('add', '-A'); s.both('commit', *r.choice([['-m', f'work {s.steps}'], ['-qm', f'work {s.steps}'], ['-m', f'fix: step {s.steps}', '-m', 'With a body.\n\n- one\n- two']]))
        elif do == 'part': s.both('add', some()); s.both('commit', '-qam', f'all tracked {s.steps}')
        elif do == 'paths': p = some(); s.both('commit', '-m', f'only one {s.steps}', '--', p)
        elif do == 'amend': s.both('add', '-u'); s.both('commit', '--amend', '--no-edit')
        elif do == 'branch': s.both('checkout', *r.choice([['-b'], ['-q', '-b']]), f'agent/{s.i}-{s.seed}-{s.steps}')
        elif do == 'away':
            s.both('checkout', '-q', f'HEAD~{r.randint(1, 4)}'); s.both('status', '--short'); s.both(*r.choice([['checkout', '-q'], ['switch', '-q']]), f'agent/{s.i}')
        elif do == 'restore': s.both('restore', some())
        elif do == 'undo': s.both('checkout', '--', some())
        elif do == 'staged': s.both('add', '-A'); s.both('restore', '--staged', some()); s.both('restore', '--source', 'HEAD~1', '--staged', '--worktree', some())
        elif do in ('merge', 'pick', 'rebase'):
            s.both('add', '-A'); s.both('commit', '-qm', f'before {do} {s.steps}')
            at = f'agent/{s.i}'; s.both(*{'merge': ['merge', '--no-edit', at], 'pick': ['cherry-pick', at], 'rebase': ['rebase', at]}[do])
            for w in s.w:
                for what in ('merge', 'cherry-pick', 'rebase'): run(R, what, '--abort', cwd=w, env=s.env())
        elif do == 'reset': s.both('reset', '-q', r.choice(['--hard', '--mixed', '--soft']), f'HEAD~{r.randint(0, 2)}')
        elif do == 'force': s.both('checkout', '-q', '-f', r.choice([f'agent/{s.i}', 'HEAD~2']))
        elif do == 'look': s.both('status', '--porcelain'); s.both('log', '--oneline', '-3'); s.both('diff', '--stat')
        s.compare(s.steps % 40 == 0)
    def compare(s, deep=False):
        a, b = (s.state(w, deep) for w in s.w)
        for k in a:
            if a[k] != b[k]: x, y = a[k].splitlines(), b[k].splitlines(); p, q = set(x), set(y); s.fail(f'{k}: {[l for l in x if l not in q][:3]} / {[l for l in y if l not in p][:3]}')
    def locks(s, own):
        """Locks that stay. A clean-up beside us may hold one for a moment, which is no fault."""
        look = lambda: {f for f in os.listdir(own) if 'lock' in f and f != 'locked'}; left = look()
        for _ in range(20):
            if not left: break
            time.sleep(.1); left &= look()
        return sorted(left)
    def state(s, w, deep):
        g = lambda *a: run(R, *a, cwd=w, env={'GIT_OPTIONAL_LOCKS': '0'})[1]
        own = run(R, 'rev-parse', '--absolute-git-dir', cwd=w)[1].decode().strip(); out = {'index': g('ls-files', '-s', '-v'), 'HEAD': open(own + '/HEAD', 'rb').read(), 'status': g('status', '--porcelain'), 'log': open(own + '/logs/HEAD', 'rb').read(),
               'refs': g('for-each-ref', f'refs/heads/agent/{s.i}', f'refs/heads/agent/{s.i}-*', f'refs/saves/checkpoints/{s.i}'), 'locks': b'\n'.join(f.encode() for f in s.locks(own))}
        if deep:
            # Every name, mode and size; contents of what was touched and of a sample. All contents would be 37 GB a round.
            c = os.path.dirname(os.path.dirname(own)); names = sorted({f.decode() for f in g('ls-files', '-z', '-c', '-o', '--exclude-standard').split(b'\0') if f}); some = set(random.Random(s.steps).sample(names, min(300, len(names)))) | s.touched; lines = []
            for f in names:
                p = f'{w}/{f}'
                try: t = os.lstat(p)
                except OSError: lines.append(f + ' gone'); continue
                lines.append(f'{f} {t.st_mode:o} {t.st_size} ' + (os.readlink(p) if os.path.islink(p) else hashlib.sha1(open(p, 'rb').read()).hexdigest() if f in some and os.path.isfile(p) else ''))
            out['files'] = '\n'.join(lines).encode()
            for f in sorted(f for f in os.listdir(c + '/logs/refs/heads/agent') if re.fullmatch(rf'{s.i}(-.*)?', f) and not f.endswith('.lock')): out['log ' + f] = open(f'{c}/logs/refs/heads/agent/{f}', 'rb').read()
        return out

def trial(top, seconds, seed):
    count = sum(1 for f in os.listdir(top + '/real') if re.fullmatch(r'w\d+', f)); stop = threading.Event(); cleaned = collections.Counter(); trouble = []
    for f in os.listdir(top): f.startswith('hand') and os.unlink(f'{top}/{f}')
    def clean(u):
        r = random.Random(f'{seed}{u}')
        while not stop.wait(r.uniform(.5, 3)):
            a = r.choice([['gc', '--quiet'], ['repack', '-d', '-q'], ['pack-refs', '--all'], ['maintenance', 'run', '--task=loose-objects'], ['maintenance', 'run', '--auto', '--quiet'], ['gc', '--auto', '--quiet'], ['worktree', 'prune']]); ours = u == 'mixed' and a[0] in ('gc', 'maintenance') and 'gc' in ONLY + ['gc'] * (not ONLY)
            x = run(O if ours else R, *a, cwd=f'{top}/{u}/repo', env={'HANDOFF': top + '/handclean'}); cleaned[a[0] + ' by ours' * ours] += 1
            if x[0]: trouble.append(f'CLEAN {u} {a}: {x[2][-300:]}')
    for u in ('real', 'mixed'):
        for f in subprocess.run(['find', f'{top}/{u}/repo/.git', '-name', '*.lock'], capture_output=True, text=True).stdout.split(): os.unlink(f)
    # An earlier version set this, and then most commands went to the original and proved nothing.
    for u in ('real', 'mixed'): run(R, 'config', '--unset-all', 'core.abbrev', cwd=f'{top}/{u}/repo')
    # A second promisor remote that always fails, asked before the good one.
    dead = top + '/dead'; open(dead, 'w').write('#!/bin/sh\nexit 1\n'); os.chmod(dead, 0o755)
    for u in ('real', 'mixed'):
        for k, v in (('url', 'file://' + top + '/mirror'), ('promisor', 'true'), ('partialclonefilter', 'blob:none'), ('uploadpack', dead)): run(R, 'config', 'remote.also.' + k, v, cwd=f'{top}/{u}/repo')
    with cf.ThreadPoolExecutor(8) as pool: sessions = list(pool.map(lambda i: Session(top, i, seed), range(count))); list(pool.map(Session.level, sessions))
    print('both copies are level,', sum(len(s.bad) for s in sessions), 'differences', flush=True)
    # What a program asks all the time, next to everything else.
    def ask(u):
        r = random.Random(f'{seed}{u}ask')
        while not stop.wait(r.uniform(.1, .6)): run(R, *r.choice([['status', '--porcelain=2', '--branch'], ['rev-parse', 'HEAD'], ['-c', 'diff.autoRefreshIndex=false', 'diff', '--numstat', 'HEAD']]), cwd=f'{top}/{u}/w{r.randrange(count)}', env={'GIT_OPTIONAL_LOCKS': '0'})
    def play(line, end):
        """One worker: takes a session, does a few steps and puts it back in the line."""
        while time.time() < end:
            try: s = line.popleft()
            except IndexError: return
            for _ in range(3):
                # A slip of this script is reported like any other problem and doesn't end the run.
                try:
                    if len(s.bad) < 3: s.step()
                except Exception as e: s.fail(f'the trial itself: {type(e).__name__} {e} at line {e.__traceback__.tb_next.tb_lineno if e.__traceback__.tb_next else 0}')
            line.append(s)
    def judge():
        for u in ('real', 'mixed'):
            x = run(R, 'fsck', '--no-dangling', '--connectivity-only', cwd=f'{top}/{u}/repo'); lines = [l for l in (x[1] + x[2]).decode().splitlines() if not l.startswith(('notice', 'dangling', 'Checking'))]
            if x[0] or lines: trouble.append(f'FSCK {u}: {x[0]} {lines[:3]}')
            left = [os.path.join(p, f) for p, _, fs in os.walk(f'{top}/{u}/repo/.git') for f in fs if f.endswith('.lock')]
            if left: trouble.append(f'LOCKS {u}: {left[:3]}')
    began = time.time(); rounds = 0; line = collections.deque(sessions)
    while time.time() - began < seconds and len(trouble) + sum(len(s.bad) for s in sessions) < 12:
        stop.clear(); helpers = [threading.Thread(target=f, args=(u,)) for f in (clean, ask) for u in ('real', 'mixed')]; [h.start() for h in helpers]
        end = min(time.time() + 240, began + seconds)
        with cf.ThreadPoolExecutor(10) as pool: [f.result() for f in [pool.submit(play, line, end) for _ in range(10)]]
        stop.set(); [h.join() for h in helpers]; judge(); rounds += 1
        print(f'{time.time() - began:.0f} s: round {rounds}, {sum(s.steps for s in sessions)} steps, {sum(s.lazies for s in sessions)} checkpoints with missing contents, {len(trouble) + sum(len(s.bad) for s in sessions)} problems', flush=True)
    with cf.ThreadPoolExecutor(8) as pool: list(pool.map(lambda s: s.compare(True), sessions))
    bad = [b for s in sessions for b in s.bad] + trouble; n = sum((s.n for s in sessions), collections.Counter()); times = collections.defaultdict(list)
    for s in sessions:
        for k, v in s.time.items(): times[k] += v
    hand = collections.Counter(next((w for w in l.split() if w in n), '?') for f in os.listdir(top) if f.startswith('hand') for l in open(f'{top}/{f}', errors='replace'))
    mid = lambda v: sorted(v)[len(v) // 2] * 1000 if v else 0
    for k, v in n.most_common(): print(f'{k}: {v} calls, {len(times[k, "ours"])} by ours, {hand[k]} of them handed over; median git {mid(times[k, "git"]):.1f} ms, ours {mid(times[k, "ours"]):.1f} ms')
    idle = [k for k in n if len(times[k, 'ours']) > 20 and hand[k] >= len(times[k, 'ours'])]
    if idle: print('NOT TESTED, always handed over:', ' '.join(idle))
    if os.path.exists(top + '/handclean'): print('clean-ups of ours handed over:', dict(collections.Counter(l.split(' ')[0] + ' ' + l.strip().split(' ')[-1] for l in open(top + '/handclean'))))
    print('\n'.join(bad[:int(os.environ.get('SHOW', 8))])); print(f'trial: {sum(s.steps for s in sessions)} steps, {sum(n.values())} calls in each copy, {sum(1 for s in sessions if s.steps)} of {count} worktrees, clean-ups {dict(cleaned)}, {sum(s.lazies for s in sessions)} checkpoints with missing contents, fsck after each of {rounds} rounds; {len(bad)} problems')

if sys.argv[1] == 'setup': setup(sys.argv[2], sys.argv[3], int(sys.argv[4]) if sys.argv[4:] else 32)
else: trial(sys.argv[2], float(sys.argv[3]), int(sys.argv[4]) if sys.argv[4:] else 1)
