"""An object that exists already is used again: git makes it new, so that a clean-up at that moment keeps it.
Compares with git, for loose objects, packs and packs of leftovers: what got a new time, what a new copy.
usage: renew.py"""
import concurrent.futures as cf, itertools, os, shutil, subprocess, tempfile, time
home = os.path.expanduser('~'); R = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/dist/git'); d = tempfile.mkdtemp(prefix='renew-', dir='/dev/shm'); hand = d + '/handoff'; open(hand, 'w').close()
env = {'PATH': os.environ['PATH'], 'HOME': d, 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_ORIGINAL': os.path.dirname(os.path.abspath(__file__)) + '/original.sh', 'HANDOFF': hand, **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'), ('DATE', '1700000000 +0000'))}}
def git(*a, cwd, exe=R, inp=''): r = subprocess.run([exe, *a], cwd=cwd, env=env, input=inp, capture_output=True, text=True); return r.returncode, r.stdout, r.stderr
def litter(git, w, n=40):
    """Many small packs, as many fetches leave them: objects are looked up in another way then."""
    for k in range(n): i = [git('hash-object', '-w', '--stdin', cwd=w, inp=f'litter {k} {j}')[1].strip() for j in range(2)]; git('pack-objects', '-q', '.git/objects/pack/pack', cwd=w, inp='\n'.join(i) + '\n')
LAST = {'add': ['add', '-A'], 'write-tree': ['write-tree'], 'hash-object': ['hash-object', '-w', '--stdin'], 'commit': ['commit', '-qm', 'again'], 'commit -a': ['commit', '-qam', 'again']}
def make(w, how, cmd):
    """The objects of `cmd` were made once, then nothing referred to them any more, and all of it is old."""
    os.makedirs(w + '/s'); git('init', '-q', '-b', 'main', cwd=w); open(w + '/s/f', 'w').write('one\n'); git('add', '-A', cwd=w); git('commit', '-qm', 'first', cwd=w); git('repack', '-adq', cwd=w)
    open(w + '/s/f', 'w').write('two\n'); git('add', '-A', cwd=w); git('commit', '-qm', 'again', cwd=w); git('tag', 'keep', cwd=w)
    if how in ('pack', 'many packed'): git('repack', '-adq', cwd=w)
    if how.startswith('many'): litter(git, w)
    git('reset', '-q', '--hard' if cmd in ('add', 'commit -a') else '--soft', 'HEAD~', cwd=w); git('tag', '-d', 'keep', cwd=w); git('reflog', 'expire', '--expire=now', '--all', cwd=w); os.path.exists(w + '/.git/ORIG_HEAD') and os.unlink(w + '/.git/ORIG_HEAD')
    if cmd in ('add', 'commit -a'): open(w + '/s/f', 'w').write('two\n')
    elif how == 'cruft': git('rm', '-rq', '--cached', '.', cwd=w)
    if how == 'cruft': git('repack', '--cruft', '-dq', cwd=w)
    if cmd not in ('add', 'commit -a') and how == 'cruft': i = git('hash-object', 's/f', cwd=w)[1].strip(); git('update-index', '--add', '--cacheinfo', f'100644,{i},s/f', cwd=w)
    # The cached tree would spare the index the work.
    if cmd == 'write-tree': git('update-index', '--force-remove', 'x', cwd=w); i = git('ls-files', '-s', cwd=w)[1]; os.unlink(w + '/.git/index'); git('update-index', '--index-info', cwd=w, inp=i)
    for p, _, fs in os.walk(w + '/.git/objects'):
        for f in fs: os.utime(os.path.join(p, f), (1.6e9, 1.6e9))
def view(w):
    out = {}
    for p, _, fs in os.walk(w + '/.git/objects'):
        for f in fs: q = os.path.join(p, f); out[q[len(w):]] = os.stat(q).st_mtime > 1.7e9
    return out
def case(x):
    how, cmd = x; w = f'{d}/{how}-{cmd}'.replace(' ', ''); make(w, how, cmd); got = []
    for exe in (R, O): t = w + '-t'; shutil.rmtree(t, ignore_errors=True); shutil.copytree(w, t); r = git(*LAST[cmd], cwd=t, exe=exe, inp='two\n'); got.append((r, view(t), git('ls-files', '-s', cwd=t), git('rev-parse', 'HEAD', cwd=t)))
    (a, b), new = got, sorted(k for k, v in got[0][1].items() if v)
    # Ours may renew more: it does for loose trees the index knows already. Less would be a danger.
    less = [k for k in new if not b[1].get(k)]
    if less or sorted(a[1]) != sorted(b[1]) or (a[0], a[2:]) != (b[0], b[2:]): return f'DIFF {how} {cmd}: {a[0]} {b[0]} ' + str(sorted(set(a[1].items()) ^ set(b[1].items())))
    return None if new else f'DIFF {how} {cmd}: the test itself renews nothing {a[0]} {sorted(a[1])}'
with cf.ThreadPoolExecutor(8) as pool: cases = list(itertools.product(('loose', 'pack', 'cruft', 'many packed', 'many loose'), LAST)); bad = [b for b in pool.map(case, cases) if b]
print('\n'.join(b[:700] for b in bad)); print(f'same: {len(cases)} ways to use an old object again, {len(bad)} differences; {len(open(hand).read().splitlines())} handed to the original'); shutil.rmtree(d)
