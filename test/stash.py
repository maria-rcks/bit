"""stash: ours against real git, several calls one after another in random working trees. Files, index, the stash's
commits, refs/stash with its reflog, words and exit status have to be the same after every call.
SPOIL=NAME puts an altered git in our place; the test has to find each."""
import re, collections, concurrent.futures as cf, os, random, shutil, subprocess, sys, tempfile
home = os.path.expanduser('~'); R = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/dist/git'); d = tempfile.mkdtemp(prefix='st-', dir='/dev/shm')
base = {'PATH': os.environ['PATH'], 'HOME': d, 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_EDITOR': 'true', 'BLOOD_GIT_ORIGINAL': os.path.dirname(os.path.abspath(__file__)) + '/original.sh', **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'), ('DATE', '1700000000 +0000'))}}
SPOILS = {'index': '"$G" "$@"; s=$?; case "$2" in pop|apply) "$G" add -u;; esac; exit $s', 'untracked': '[ "$2" = push ] && { shift 2; for a; do [ "$a" = -u ] || set -- "$@" "$a"; shift; done; set -- stash push "$@"; }; "$G" "$@"', 'keep': '[ "$2" = pop ] && { shift 2; set -- stash apply "$@"; }; "$G" "$@"',
          'message': '"$G" "$@"; s=$?; [ -f .git/logs/refs/stash ] && sed -i "s/WIP on/wip on/" .git/logs/refs/stash; exit $s', 'order': '[ "$2" = drop ] && set -- stash drop "stash@{0}"; "$G" "$@"', 'status': '"$G" "$@"; exit 0'}
if os.environ.get('SPOIL'): O = d + '/spoiled'; open(O, 'w').write(f'#!/bin/sh\nG={R}\n' + SPOILS[os.environ['SPOIL']] + '\n'); os.chmod(O, 0o755)
def run(exe, *a, cwd, env={}): r = subprocess.run([exe, *a], cwd=cwd, env={**base, **env}, capture_output=True, stdin=subprocess.DEVNULL); return r.returncode, r.stdout, r.stderr
def shape(g):
    out = {'refs': run(R, 'for-each-ref', cwd=g), 'stages': run(R, 'ls-files', '-s', '-v', '-z', cwd=g)[1].split(b'\0'), 'status': run(R, 'status', '--porcelain=v2', '-z', '--ignored', cwd=g)[1].split(b'\0'), 'list': run(R, 'stash', 'list', cwd=g), 'fsck': run(R, 'fsck', '--no-dangling', cwd=g)[0]}
    for l in out['list'][1].splitlines():
        name = l.split(b':')[0].decode(); out[name] = run(R, 'cat-file', 'commit', name, cwd=g)
        for p in ('^2', '^3'): c = run(R, 'cat-file', 'commit', name + p, cwd=g); out[name + p] = c, run(R, 'ls-tree', '-r', name + p, cwd=g) if not c[0] else None
    for p, ds, fs in os.walk(g):
        if p == g: ds.remove('.git')
        for x in ds + fs: q = f'{p}/{x}'; s = os.lstat(q); out[q[len(g):]] = (oct(s.st_mode), os.readlink(q) if os.path.islink(q) else open(q, 'rb').read() if os.access(q, 4) and os.path.isfile(q) else '')
    for f in ('ORIG_HEAD', 'MERGE_HEAD', 'MERGE_MSG', 'AUTO_MERGE', 'logs/HEAD', 'logs/refs/stash', 'index.stash'):
        if os.path.exists(f'{g}/.git/{f}'): out[f] = open(f'{g}/.git/{f}', 'rb').read()
    out['left'] = sorted(f for p, _, fs in os.walk(g + '/.git') for f in fs if 'lock' in f or 'stash.' in f); return out
NAMES = ['a', 'b c', 'd/e', 'd/f', 'é', 'run', 'new', 'd/new', 'z/y', 'ign', 'x.bat']
def edit(r, g, k):
    for _ in range(k):
        p = f'{g}/{r.choice(NAMES)}'; x = r.random()
        try:
            if x < .45 and os.path.isfile(p): l = open(p, 'rb').read().splitlines(True); i = r.randint(0, len(l)); l[i:i + r.randint(0, 2)] = [b'changed %d\n' % r.randint(0, 9)] * r.randint(0, 2); open(p, 'wb').write(b''.join(l))
            elif x < .75: os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(r.choice([b'', b'one\n', b'line %d\n' % r.randint(0, 9) * 9, b'bin\0', b'cr\r\n']))
            elif x < .86: os.unlink(p)
            elif x < .87: os.unlink(p); os.mkdir(p)
            elif x < .89: os.makedirs(f'{g}/' + r.choice(['z/e/f', 'd/e e', 'leer']), exist_ok=True)
            elif x < .93: os.path.isfile(p) and os.chmod(p, os.stat(p).st_mode ^ 0o111)
            else: run(R, 'add', '--', r.choice(NAMES), cwd=g)
        except OSError: pass
def odd(r, g):
    """A changed file nobody may read, or a folder that has become a link to another place."""
    if r.random() < .5:
        p = f"{g}/{r.choice(NAMES)}"
        if os.path.isfile(p) and not os.path.islink(p): open(p, 'ab').write(b'more\n'); os.chmod(p, 0)
    elif os.path.isdir(g + '/d') and not os.path.islink(g + '/d'): os.rename(g + '/d', g + '/.git/away'); os.symlink('.git/away', g + '/d')
def inside(r, m): return '' if r.random() < .7 else r.choice(sorted(os.path.relpath(p, m) for p, _, _ in os.walk(m) if '/.git' not in p))
def call(r, some):
    n = r.choice([[], [], [], ['stash@{0}'], ['stash@{1}'], ['1'], ['stash@{7}']]); q = r.choice([[], [], ['-q']])
    if some and r.random() < .55: return r.choice([['stash', 'pop', *q]] * 5 + [['stash', 'pop', *n], ['stash', 'apply', *q], ['stash', 'apply', *q, *n], ['stash', 'pop', '--index'], ['stash', 'drop', *n]])
    name = lambda: r.choice(NAMES + ['.', 'd', '*', ':!a', 'nope', ':/', '../a'])
    if r.random() < .5: return ['stash', *r.choice([['push'], ['push'], ['push', '-m', 'words'], []]), *r.sample(['-u', '-k', '-a', '-q', '-S', '--no-keep-index'], r.choice([0, 0, 1, 1, 2])), *r.choice([[], ['--', name()], ['--', name()], ['--', name(), name()]])]
    return r.choice([['stash']] * 3 + [['stash', 'push', *q], ['stash', 'push', '-u', *q], ['stash', '-u'], ['stash', 'push', '-m', 'my words', *q], ['stash', 'push', '-um', 'both'], ['stash', 'push', '-k'], ['stash', 'save', 'old words'], ['stash', 'push', '-a'], ['stash', 'push', '--', 'a'], ['stash', 'push', '--staged']]
        + [['stash', 'pop', *q]] * 4 + [['stash', 'pop', *n], ['stash', 'pop', '--index'], ['stash', 'apply', *q, *n], ['stash', 'apply', *n], ['stash', 'drop', *q, *n], ['stash', 'drop', *n], ['stash', 'clear'], ['stash', 'list'], ['stash', 'show', *n], ['stash', 'create'], ['stash', 'create', 'some', 'words'], ['stash', 'store', 'stash@{1}'], ['stash', 'store', '-m', 'again', 'HEAD'], ['stash', 'branch', 'from', *n], ['stash', 'branch', 'from'], ['stash', 'branch', 'main']])
def rare(seed, git, names, **more):
    """Now and then a sparse checkout: files left out by patterns or by folders. SPARSE=1 makes it every time."""
    r = random.Random(f'sparse {seed}'); tops = sorted({n.split('/')[0] for n in names if '/' in n})
    if r.random() > float(os.environ.get('SPARSE', .08)): return
    if tops and r.random() < .3: git('sparse-checkout', 'set', '--cone', '--skip-checks', *r.sample(tops, r.randrange(min(3, len(tops) + 1))), **more)
    else: git('sparse-checkout', 'set', '--no-cone', *r.choice([[], ['/*']]), *['/' + n for n in r.sample([n for n in names if '\n' not in n], r.randrange(5))], *r.choice([[], [], ['!/' + r.choice([n for n in names if '\n' not in n])], ['.git*']]), **more)
def case(seed):
    r = random.Random(seed); w = f'{d}/{seed}'; m = w + '/m'; os.makedirs(m); bad = []; n = collections.Counter(); git = lambda *a: run(R, *a, cwd=m); git('init', '-q', '-b', 'main')
    if r.random() < .5: open(m + '/.gitignore', 'w').write('ign\n')
    if r.random() < .15: open(m + '/.gitattributes', 'w').write(r.choice(['* text=auto eol=lf\n*.bat text eol=crlf\n', '* text=auto\n', 'a filter=no\n']))
    if r.random() < .96: edit(r, m, 9); git('add', '-A'); git('commit', '-qm', 'one\n\nbody', '--allow-empty'); edit(r, m, 3); git('commit', '-qam', 'two', '--allow-empty')
    if r.random() < .15: git('checkout', '-q', '--detach')
    rare(seed, git, NAMES)
    if r.random() < .15: git('config', *r.choice([('stash.showIncludeUntracked', 'true'), ('core.abbrev', '9'), ('merge.conflictStyle', 'diff3'), ('status.short', 'true'), ('core.logAllRefUpdates', 'false'), ('core.logAllRefUpdates', 'always'), ('core.commentChar', ';')]))
    if r.random() < .15: git('config', 'color.ui', 'false')
    # A clone made shallow later: the commits beyond are still there, but git no longer knows of them.
    if r.random() < .3: open(m + '/.git/shallow', 'wb').write(b''.join(sorted({git('rev-parse', x)[1] for x in r.sample(['HEAD', 'HEAD~1'], r.choice([1, 1, 2])) if not git('rev-parse', '-q', '--verify', x)[0]})))
    for step in range(7):
        # Rules that are put away with the files they speak for, and come back with them.
        rules = seed % 6 == 0 and step in (1, 2)
        if rules and step == 1: open(m + '/.gitattributes', 'w').write(r.choice(['* text eol=crlf\n', '* text eol=crlf\n', '* text\n', '# none\n'])); open(m + '/fresh', 'wb').write(r.choice([b'1\n2\n', b'1\r\n2\r\n']))
        some = bool(git('stash', 'list')[1]); edit(r, m, r.choice([0, 0, 1, 1]) if some else r.choice([1, 2, 3])); r.random() < .15 and git('add', '-A'); r.random() < (.5 if some else .1) and git('commit', '-qam', f'step {step}'); strange = r.random() if r.random() < .03 else None; a = [['stash', '-u'], ['stash', 'pop']][step - 1] if rules else call(r, some); at = inside(r, m); git('update-index', '-q', '--refresh'); got = []
        # With paths git leaves a mode that was staged by itself where it is: a difference we want.
        if '--' in a: [git('reset', '-q', '--', l.split('\t')[1]) for l in git('-c', 'core.quotepath=off', 'diff-index', '--cached', 'HEAD')[1].decode(errors='replace').splitlines() if l.split()[2] == l.split()[3]]
        # Dates as people and scripts write them; ours reads only the plain one.
        when = {} if seed % 4 else {f'GIT_{x}_DATE': random.Random(seed * 9 + step).choice(['2026-01-02 12:00:00 +0000', '2026-01-02T12:00:00Z', 'Fri, 2 Jan 2026 12:00:00 -0930', '@0 +0000', '4102444800 +1400']) for x in ('AUTHOR', 'COMMITTER')}
        for exe, k in ((R, 'r'), (O, 'o')):
            t = f'{w}/{k}'; shutil.rmtree(t, ignore_errors=True); shutil.copytree(m, t, symlinks=True); run(R, 'update-index', '-q', '--refresh', cwd=t); strange and odd(random.Random(strange), t); open(w + '/hand', 'w').close(); x = run(exe, *a, cwd=f'{t}/{at}', env={'HANDOFF': w + '/hand', **when})
            # With paths git goes through `apply`, which speaks up about spaces at line ends. Ours doesn't.
            got.append(((*x[:2], re.sub(rb'(<stdin>:\d+: [^\n]*\n[^\n]*\n)|(warning: (squelched \d+ whitespace errors?|\d+ lines? (adds?|applied) [^\n]*)\n)', b'', x[2]).replace(t.encode(), b'TOP')), shape(t)))
        what = a[1] if len(a) > 1 and a[1] in ('pop', 'apply', 'drop') else 'push' if a[-1] not in ('clear', 'list', 'create') and (len(a) == 1 or a[1] in ('push', '-u')) else 'other'; theirs = any(l.split()[:1] == ['stash'] for l in open(w + '/hand')); n[what] += got[0][0][0] == 0; n[what + ' ours'] += got[0][0][0] == 0 and not theirs; n['calls'] += 1; n['conflicts'] += b'CONFLICT' in got[0][0][1]; n['conflicts ours'] += b'CONFLICT' in got[0][0][1] and not theirs
        # In a sparse checkout git leaves the empty folder of files that are left out.
        if os.path.exists(m + '/.git/info/sparse-checkout'): [g.pop(k) for _, g in got for k in [k for k, v in g.items() if isinstance(v, tuple) and v[0] == '0o40755' and v[1] == '']]
        if got[0] != got[1]: x, y = got[0][1], got[1][1]; bad.append(f'DIFF seed {seed} step {step} in {at!r} {a}: said {got[0][0]} / {got[1][0]} | ' + str([(k, x.get(k), y.get(k)) for k in {**x, **y} if x.get(k) != y.get(k)][:3])[:900])
        shutil.rmtree(m); os.rename(f'{w}/r', m); strange and subprocess.run(['chmod', '-R', 'u+r', m])
        if any(s for s in run(R, 'ls-files', '-u', cwd=m)[1:2] if s): r.random() < .7 and (git('checkout', '-qf', 'HEAD') or 1) and git('reset', '-q', '--hard')
    shutil.rmtree(w); return n, bad
if __name__ == '__main__':
    with cf.ProcessPoolExecutor(16) as pool: got = list(pool.map(case, range(int(sys.argv[1]) if sys.argv[1:] else 300)))
    bad = [b for _, x in got for b in x]; t = sum((n for n, _ in got), collections.Counter()); print('\n'.join(sorted(bad, key=len)[:int(os.environ.get('SHOW', 6))]))
    print(f"same: {t['calls']} calls of stash, {len(bad)} differences; ours: " + ', '.join(f"{t[k + ' ours']} of {t[k]} {k}" for k in ('push', 'pop', 'apply', 'drop', 'conflicts'))); subprocess.run(['rm', '-r', d])
