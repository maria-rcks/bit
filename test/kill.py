"""SIGKILL at every system call of a command, one run per call, then look at what is left.

strace counts `when=N` for each system call name on its own, so a point is a name and a count.
A run that wasn't killed is reported: it proves nothing. usage: kill.py [write-tree|update-ref|read-tree|add|commit|checkout|reset]"""
import collections, concurrent.futures as cf, os, re, shutil, subprocess, sys, tempfile, time
home = os.path.expanduser('~'); R = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/dist/git')
d = tempfile.mkdtemp(prefix='kill-', dir='/dev/shm'); hand = d + '/handoff'; open(hand, 'w').close()
env = {'PATH': os.environ['PATH'], 'HOME': d, 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_SLOW': os.environ.get('SLOW', '1'), 'BLOOD_GIT_ORIGINAL': os.path.dirname(os.path.abspath(__file__)) + '/original.sh', 'HANDOFF': hand,
       **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'), ('DATE', '1700000000 +0000'))}}
# One thread does all the work on files, so that every step has a fixed number.
env['BLOOD_THREADS'] = '1'
def run(*a, cwd): return subprocess.run(a, cwd=cwd, env=env, capture_output=True, text=True, errors='replace')
def git(*a, cwd): return run(R, *a, cwd=cwd).stdout.strip()
b = d + '/base'; os.mkdir(b); git('init', '-q', '-b', 'main', cwd=b); os.makedirs(b + '/a/b')
for i in range(3): open(b + '/a/b/f', 'w').write(str(i)); git('add', '-A', cwd=b); git('commit', '-qm', f'c{i}', cwd=b); git('tag', f't{i}', cwd=b); git('branch', f'b/{i}', cwd=b)
git('pack-refs', '--all', cwd=b); git('update-ref', 'refs/heads/b/1', 't0', cwd=b); git('branch', 'deep/x/y', cwd=b)
open(b + '/a/b/new', 'w').write('n'); git('add', 'a/b/new', cwd=b); c0 = git('rev-parse', 't0', cwd=b)
open(b + '/a/b/f', 'w').write('edited'); os.makedirs(b + '/n/m'); open(b + '/n/m/one', 'w').write('1'); open(b + '/n/two', 'w').write('2'); status = git('status', '--porcelain', cwd=b)
# A repository for moving around in: two branches with many differences, and local work that must survive.
sw = d + '/moves'; os.makedirs(sw + '/k'); git('init', '-q', '-b', 'main', cwd=sw)
for i in range(6): open(f'{sw}/k/{i}', 'w').write(f'main {i}'); open(f'{sw}/top{i}', 'w').write('same')
open(sw + '/mine', 'w').write('committed'); git('add', '-A', cwd=sw); git('commit', '-qm', 'main', cwd=sw); git('checkout', '-q', '-b', 'other', cwd=sw)
for i in range(3): open(f'{sw}/k/{i}', 'w').write(f'other {i}'); os.unlink(f'{sw}/k/{i + 3}'); os.makedirs(f'{sw}/new{i}/deep'); open(f'{sw}/new{i}/deep/f', 'w').write('new')
git('add', '-A', cwd=sw); git('commit', '-qm', 'other', cwd=sw); git('checkout', '-q', 'main', cwd=sw); open(sw + '/mine', 'w').write('my own work'); open(sw + '/untracked', 'w').write('mine too')
# The same with the local work put away already.
sp = d + '/away'; shutil.copytree(sw, sp, symlinks=True); git('stash', '-q', '-u', cwd=sp)
MOVES = ('checkout', 'switch', 'restore', 'reset', 'merge', 'stash')
def start(form): return sp if form[:1] == ['stash'] and form[1:2] in (['pop'], ['drop']) else sw if form[0] in MOVES else b
def kept(w):
    """After a crash of `stash` the work is in the working tree or in the stash."""
    out = []
    for name, text, where in (('mine', 'my own work', 'stash@{0}:mine'), ('untracked', 'mine too', 'stash@{0}^3:untracked')):
        if not (os.path.exists(f'{w}/{name}') and open(f'{w}/{name}').read() == text) and run(R, 'cat-file', 'blob', where, cwd=w).stdout != text: out.append(f'WORK LOST {name}')
    if git('rev-parse', '-q', '--verify', 'HEAD', cwd=w) != git('rev-parse', 'main', cwd=w): out.append('HEAD LOST')
    r = run(R, 'reset', '-q', '--hard', cwd=w); r2 = run(R, 'stash', 'list', cwd=w)
    if r.returncode or r2.returncode or r2.stderr: out.append(f'NO WAY BACK {r.stderr[:80]} {r2.stderr[:80]}')
    return out
def crashed(w, hard):
    """What must hold in `moves` after a crash at any point."""
    out = []
    # `reset --hard` is there to throw changes to tracked files away; untracked ones stay even then.
    if open(w + '/untracked').read() != 'mine too' or not hard and open(w + '/mine').read() != 'my own work': out.append('WORK LOST')
    if git('rev-parse', '-q', '--verify', 'HEAD', cwd=w) not in (git('rev-parse', 'main', cwd=w), git('rev-parse', 'other', cwd=w)): out.append('HEAD LOST')
    for i in range(6):
        p = f'{w}/k/{i}'
        # git writes in place too: killed there, it leaves a file cut short, whose content is in the store.
        if os.path.exists(p) and not any(t.startswith(open(p).read()) for t in (f'main {i}', f'other {i}')): out.append(f'HALF WRITTEN k/{i}')
    os.unlink(w + '/untracked')
    for branch in ('other', 'main'):
        r = run(R, 'checkout', '-q', '-f', branch, cwd=w); left = git('status', '--porcelain', '-uno', cwd=w)
        if r.returncode or left: out.append(f'NO WAY BACK {r.stderr[:80]} {left[:80]}')
    return out
FORMS = {'checkout': [['checkout', '-q', 'other'], ['checkout', '--detach', 'other'], ['checkout', '-q', '-b', 'fresh', 'other'], ['checkout', 'other', '--', 'k', 'new1'], ['restore', '--source', 'other', '-SW', 'k'], ['switch', '-c', 'fresh']], 'reset': [['reset', '--hard', 'other'], ['reset', '-q', 'other'], ['reset', '--soft', 'other']], 'merge': [['merge', 'other'], ['merge', '-q', '--no-ff', '--no-edit', 'other']], 'stash': [['stash'], ['stash', 'push', '-q', '-u'], ['stash', 'pop', '-q'], ['stash', 'drop']], 'commit': [['commit', '-qm', 'x'], ['commit', '-qam', 'x'], ['commit', '-m', 'x', '--', 'a/b/new'], ['commit', '-q', '--amend', '--no-edit']], 'add': [['add', '-A'], ['add', 'n/two']], 'read-tree': [['read-tree', 't0']], 'write-tree': [['write-tree']], 'update-ref': [['update-ref', 'refs/heads/main', c0], ['update-ref', 'HEAD', c0], ['update-ref', 'refs/heads/new/one', c0], ['update-ref', '-d', 'refs/heads/b/1'], ['update-ref', '-d', 'refs/heads/deep/x/y']]}
def refs(cwd): return dict([('index', git('ls-files', '-s', cwd=cwd))] if FORM in ('read-tree', 'add') else [], **dict(l.split()[::-1] for l in git('for-each-ref', '--format=%(objectname) %(refname)', cwd=cwd).splitlines()))
def locks(cwd): return [os.path.join(p, f) for p, _, fs in os.walk(cwd + '/.git') for f in fs if 'lock' in f or f.endswith('.new')]
FORM = ''; before, status, bad, points, missed = refs(b), git('status', '--porcelain', cwd=b), [], 0, []
def one(form, name, nth, after, out):
    w = tempfile.mkdtemp(prefix='w-', dir=d); os.rmdir(w); shutil.copytree(start(form), w, symlinks=True); say = lambda t: bad.append(f'{t} at {name} {nth}: {" ".join(form)}')
    r = run('strace', '-o', '/dev/null', '-e', f'trace={name}', '-e', f'inject={name}:signal=KILL:when={nth}', O, *form, cwd=w)
    if r.returncode not in (137, -9):
        # How often memory is mapped and threads meet varies from run to run, so the last few may not be reached.
        if name in ('mmap', 'munmap', 'brk', 'mprotect', 'madvise', 'clone', 'clone3', 'futex', 'rt_sigprocmask', 'sched_yield'): missed.append(name)
        else: say(f'NOT KILLED (status {r.returncode})')
    end = time.time() + 2
    while locks(w) and time.time() < end: time.sleep(.005)
    if locks(w): say(f'STALE {locks(w)}')
    if form[0] in MOVES:
        for t in kept(w) if form[0] == 'stash' and form[1:] != ['drop'] else [] if form[0] == 'stash' else crashed(w, '--hard' in form): say(t)
        f = [l for l in run(R, 'fsck', '--strict', cwd=w).stdout.splitlines() if not l.startswith(('dangling', 'notice'))]
        if f: say(f'FSCK {f[:2]}')
        shutil.rmtree(w); return
    now = refs(w)
    if form[0] == 'commit':
        # The commit's own times differ from run to run, so states are compared by what they hold.
        view = lambda r_, c: (git('rev-parse', '-q', '--verify', 'main^{tree}', cwd=c), {k: v for k, v in r_.items() if k != 'refs/heads/main'}, git('rev-list', '--count', 'main', cwd=c))
        moved = view(now, w) == CM
        if not moved and now != before: say('REFS neither old nor new')
        log = [l.split() for l in open(w + '/.git/logs/HEAD')]
        if any(p[1] != q[0] for p, q in zip(log, log[1:])): say('LOG broken')
        # git itself moves the ref before the index, so a crash between the two leaves the files staged.
    elif now != before and now != after: say('REFS neither old nor new')
    if git('status', '--porcelain', cwd=w) != status and form[0] == 'write-tree': say('STATUS')
    f = [l for l in (run(R, 'fsck', '--strict', cwd=w).stdout + run(R, 'reflog', 'show', 'main', cwd=w).stderr).splitlines() if not l.startswith(('dangling', 'notice'))]
    if f: say(f'FSCK {f[:2]}')
    if now == before or form[0] == 'write-tree':
        again = run(O, *form, cwd=w)
        if (again.returncode, again.stdout if form[0] != 'commit' or '-q' in form else '') != (out[0], out[1] if form[0] != 'commit' or '-q' in form else '') or (refs(w) != after if form[0] != 'commit' else view(refs(w), w) != CM): say(f'RETRY {again}')
    shutil.rmtree(w)
with cf.ThreadPoolExecutor(8) as pool:
    for form in [f for k in (sys.argv[1:] or FORMS) for f in FORMS[k]]:
        FORM = form[0]; before = refs(b)
        w = d + '/full'; shutil.copytree(start(form), w, symlinks=True); r = run('strace', '-o', d + '/log', O, *form, cwd=w); after = refs(w); CM = (git('rev-parse', '-q', '--verify', 'main^{tree}', cwd=w), {k: v for k, v in after.items() if k != 'refs/heads/main'}, git('rev-list', '--count', 'main', cwd=w)); shutil.rmtree(w)
        seen, todo = collections.Counter(), []
        for l in open(d + '/log', errors='replace'):
            m = re.match(r'(\w+)\(', l)
            if m and m[1] not in ('execve', 'exit_group'): seen[m[1]] += 1; todo.append((m[1], seen[m[1]]))
        # A guardian that dies, or was never born, must not change the outcome.
        for how, extra in (('no fork', ['-e', 'trace=fork,clone', '-e', 'inject=fork,clone:error=EAGAIN']), ('dead guardian', None)):
            w = tempfile.mkdtemp(prefix='g-', dir=d); os.rmdir(w); shutil.copytree(start(form), w, symlinks=True)
            if extra: r2 = run('strace', '-o', '/dev/null', *extra, O, *form, cwd=w)
            else: r2 = run('strace', '-f', '-o', '/dev/null', '-e', 'trace=setsid', '-e', 'inject=setsid:signal=KILL:when=1', O, *form, cwd=w)
            if r2.returncode != r.returncode or locks(w): bad.append(f'GUARDIAN {how}: status {r2.returncode} {r2.stderr[:80]} {locks(w)}: {" ".join(form)}')
            shutil.rmtree(w)
        points += len(todo); list(pool.map(lambda p: one(form, *p, after, (r.returncode, r.stdout)), todo))
print('\n'.join(sorted(bad)[:20])); print(f'kill: {points} points, {len(missed)} of them memory or thread calls not reached, {len(bad)} problems, {len(open(hand).read().splitlines())} handed to the original'); shutil.rmtree(d)
