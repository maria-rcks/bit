"""merge: ours against real git, one call each on random histories, mostly ones that only move forward, with
local, staged and untracked files about. Files, index, refs, reflogs, words and exit status have to be the same."""
import re, concurrent.futures as cf, os, random, shutil, subprocess, sys, tempfile
home = os.path.expanduser('~'); R = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/dist/git'); d = tempfile.mkdtemp(prefix='mg-', dir='/dev/shm')
base = {'PATH': os.environ['PATH'], 'HOME': d, 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_EDITOR': 'true', 'BLOOD_GIT_ORIGINAL': os.path.dirname(os.path.abspath(__file__)) + '/original.sh', **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'), ('DATE', '1700000000 +0000'))}}
def run(exe, *a, cwd, env={}): r = subprocess.run([exe, *a], cwd=cwd, env={**base, **env}, capture_output=True, stdin=subprocess.DEVNULL); return r.returncode, r.stdout, r.stderr
def inside(r, m): return '' if r.random() < .7 else r.choice(sorted(os.path.relpath(p, m) for p, _, _ in os.walk(m) if '/.git' not in p))
def fair(got):
    """What git loses and says when it puts files back after a merge it gave up on, see `merge_both.py`."""
    if not any(b'Merge with strategy' in g[0][2] for g in got): return got
    return [((g[0][0], g[0][1], re.sub(rb'<stdin>:\d+: trailing whitespace\.\n.*\n|warning: .*whitespace errors?\.?\n', b'', g[0][2])), {k: v for k, v in g[1].items() if v != ('0o40755', '') or any(q.startswith(k + '/') and v2 != ('0o40755', '') for q, v2 in g[1].items())}) for g in got]
def shape(g):
    out = {'refs': run(R, 'for-each-ref', cwd=g), 'index': run(R, 'ls-files', '-s', '-v', cwd=g)[1], 'status': run(R, 'status', '--porcelain', '--ignored', cwd=g)[1], 'fsck': run(R, 'fsck', cwd=g)[0]}
    for p, ds, fs in os.walk(g):
        if p == g: ds.remove('.git')
        for x in ds + fs: q = f'{p}/{x}'; s = os.lstat(q); out[q[len(g):]] = (oct(s.st_mode), os.readlink(q) if os.path.islink(q) else open(q, 'rb').read() if os.path.isfile(q) else '')
    for p, ds, fs in os.walk(g + '/.git'):
        for f in fs:
            if '/logs' in p or 'lock' in f or f in ('HEAD', 'ORIG_HEAD', 'MERGE_HEAD', 'MERGE_MSG', 'MERGE_MODE', 'AUTO_MERGE'): out[os.path.join(p, f)[len(g):]] = open(os.path.join(p, f), 'rb').read()
    return out
NAMES = ['a', 'b c', 'd/e', 'd/f', 'd/g/h', 'é', 'run', 'x.bat', 'two\nlines', 'log', 'z/y/x', 'd', 'long/' + 'n' * 60 + '/and/a/name.ts']
def edit(r, g, k):
    for _ in range(k):
        p = f'{g}/{r.choice(NAMES)}'; x = r.random()
        try:
            if x < .65: os.makedirs(os.path.dirname(p), exist_ok=True); os.path.isdir(p) and shutil.rmtree(p); open(p, 'wb').write(r.choice([b'', b'one\n', b'two\ntwo\n', b'a\nb\nc\nd\ne\nf\ng\n' * r.randint(1, 30), b'bin\0', b'cr\r\n', r.randbytes(20)]))
            elif x < .8: os.unlink(p)
            elif x < .9: os.path.isfile(p) and os.chmod(p, os.stat(p).st_mode ^ 0o111)
            else: os.rename(p, f'{g}/{r.choice(NAMES)}')
        except OSError: pass
def case(seed):
    r = random.Random(seed); w = f'{d}/{seed}'; m = w + '/m'; os.makedirs(m); bad = []; n = [0, 0, 0, []]; git = lambda *a: run(R, *a, cwd=m); git('init', '-q', '-b', 'main')
    if r.random() < .2: open(m + '/.gitattributes', 'w').write(r.choice(['* text=auto eol=lf\n*.bat text eol=crlf\n', '* text=auto\n', 'a filter=no\n']))
    if r.random() < .3: open(m + '/.gitignore', 'w').write('log\n')
    edit(r, m, 9); git('add', '-A'); git('commit', '-qm', 'one', '--allow-empty'); git('tag', 'start'); git('switch', '-qc', 'far')
    for k in range(r.randint(1, 4)): edit(r, m, r.randint(1, 4)); git('add', '-A'); git('commit', '-qm', f'far {k}', '--allow-empty')
    git('tag', '-am', 'x', 'note'); git('switch', '-qc', 'fork', 'start'); edit(r, m, 2); git('add', '-A'); git('commit', '-qm', 'fork', '--allow-empty')
    if r.random() < .15: git('config', *r.choice([('merge.ff', 'only'), ('merge.stat', 'false'), ('diff.renames', 'false'), ('core.abbrev', '9'), ('branch.main.mergeOptions', '--no-ff'), ('core.logAllRefUpdates', 'always'), ('merge.conflictStyle', 'diff3'), ('diff.statNameWidth', '20')]))
    if r.random() < .1: open(m + '/.git/hooks/post-merge', 'w').write('#!/bin/sh\necho hook $1\n'); os.chmod(m + '/.git/hooks/post-merge', 0o755)
    for step in range(5):
        git('checkout', '-qf', *r.choice([['main']] * 6 + [['fork'], ['--detach', 'start']])); git('clean', '-fdqx')
        if r.random() < .5: edit(r, m, r.randint(1, 2)); r.random() < .2 and git('add', '-A')
        r.random() < .08 and git('checkout', '-q', '-m', r.choice(['far', 'fork']))
        far = git('rev-parse', 'far')[1].decode().strip(); open(m + '/.git/FETCH_HEAD', 'w').write(''.join([f"{far}\tnot-for-merge\tbranch 'x' of y\n"] * r.randint(0, 2) + [f"{far}\t\tbranch 'far' of ../there\n"] * r.choice([1, 1, 1, 2, 0])))
        a = r.choice([[], [], ['--ff-only'], ['--ff-only'], ['-q'], ['-q', '--ff-only'], ['--ff'], ['--no-stat', '--ff-only'], ['--no-edit'], ['--no-commit'], ['-m', 'own words'], ['-m', 'own words', '-q'], ['--no-ff'], ['--squash']]) + [r.choice(['far', 'far', 'far', 'FETCH_HEAD', 'FETCH_HEAD', 'far~1', far, far[:10], 'note', 'start', 'main', 'HEAD', 'fork', 'nothing'])]
        e = r.choice([{}] * 6 + [{'GIT_REFLOG_ACTION': 'pull'}]); got = []
        for exe, k in ((R, 'r'), (O, 'o')):
            if k == 'r': at = inside(r, m)
            t = f'{w}/{k}'; shutil.rmtree(t, ignore_errors=True); shutil.copytree(m, t, symlinks=True); open(w + '/hand', 'w').close(); got.append((run(exe, 'merge', *a, cwd=f'{t}/{at}', env={**e, 'HANDOFF': w + '/hand'}), shape(t)))
        forward = b'Fast-forward' in (got[0][1].get('/.git/logs/HEAD') or b'').splitlines()[-1]; n[0] += 1; n[1] += forward; theirs = forward and any(l.split()[:1] == ['merge'] for l in open(w + '/hand')); n[2] += theirs; theirs and n[3].append((seed, step, a, e, open(m + '/.git/config').read().split(']')[-1].strip(), os.path.exists(m + '/.gitattributes') and open(m + '/.gitattributes').read(), git('status', '--porcelain', '--ignored')[1]))
        got = fair(got)
        if got[0] != got[1]: x, y = got[0][1], got[1][1]; bad.append(f'DIFF seed {seed} step {step} merge {a} {e}: said {got[0][0]} / {got[1][0]} | ' + str([(k, x.get(k), y.get(k)) for k in {**x, **y} if x.get(k) != y.get(k)][:3])[:700])
    shutil.rmtree(w); return n, bad
with cf.ProcessPoolExecutor(16) as pool: got = list(pool.map(case, range(int(sys.argv[1]) if sys.argv[1:] else 300)))
bad = [b for _, x in got for b in x]; t = [sum(n[k] for n, _ in got) for k in range(3)]
if os.environ.get('WHY'): print(*[x for n, _ in got for x in n[3]][:int(os.environ['WHY'])], sep='\n')
print('\n'.join(bad[:int(os.environ.get('SHOW', 7))])); print(f'same: {t[0]} merges, {len(bad)} differences; of {t[1]} that moved forward, {t[2]} went to the original'); subprocess.run(['rm', '-r', d])
