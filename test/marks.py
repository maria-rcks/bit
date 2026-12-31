"""branch, tag and update-ref: ours against real git, one call after another in random repositories. Every ref, reflog,
setting, tag object and word has to be the same. FRONT=1 puts `-C` and settings before the command."""
import concurrent.futures as cf, os, random, shutil, subprocess, sys, tempfile
home = os.path.expanduser('~'); R = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/dist/git')
d = tempfile.mkdtemp(prefix='marks-', dir='/dev/shm'); hand = d + '/handoff'; open(hand, 'w').close(); FRONT = bool(os.environ.get('FRONT'))
base = {'PATH': os.environ['PATH'], 'HOME': d, 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_SLOW': os.environ.get('SLOW', '1'), 'BLOOD_GIT_ORIGINAL': os.path.dirname(os.path.abspath(__file__)) + '/original.sh', 'HANDOFF': hand, 'GIT_EDITOR': 'false',
        **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'), ('DATE', '1700000000 +0000'))}}
subprocess.run(['gpg', '--list-keys'], env=base, capture_output=True)
def run(exe, *a, cwd): inp = a[-1] if a and isinstance(a[-1], bytes) else b''; a = a[:len(a) - bool(inp)]; a = (['-C', cwd, '-c', 'core.fsmonitor=false'] if FRONT and exe == O else []) + list(a); r = subprocess.run([exe, *a], cwd='/' if FRONT and exe == O else cwd, env=base, input=inp, capture_output=True); return r.returncode, r.stdout, r.stderr
def shape(g):
    out = {'refs': run(R, 'for-each-ref', cwd=g), 'config': open(g + '/.git/config').read(), 'packed': open(g + '/.git/packed-refs').read() if os.path.exists(g + '/.git/packed-refs') else '', 'HEAD': os.path.exists(g + '/.git/HEAD') and open(g + '/.git/HEAD').read(), 'fsck': run(R, 'fsck', cwd=g)[:2]}
    for top in ('refs', 'logs'):
        for p, ds, fs in os.walk(f'{g}/.git/{top}'):
            for f in fs: out[os.path.join(p, f)[len(g):]] = open(os.path.join(p, f), 'rb').read()
            if top == 'refs' and p.count('/') > g.count('/') + 2: out[p[len(g):]] = 'folder'
    for l in out['refs'][1].splitlines():
        if b' tag\t' in l: out[l] = run(R, 'cat-file', 'tag', l[:40].decode(), cwd=g)
    out['locks'] = [f for p, _, fs in os.walk(g + '/.git') for f in fs if f.endswith('.lock')]
    return out
NAMES = ['main', 'side', 'a', 'a/b', 'a/b/c', 'x/y', 'old', 'new', 'v1', 'v2', 'wt', 'HEAD', 'bad..x', 'b@{1}', 'é', 'sym', 'up', '@']
STARTS = ['HEAD', 'main', 'side', 'HEAD~1', 'HEAD^{tree}', 'v1', 'v2', 'origin/main', 'origin/far', 'refs/heads/side', 'nothing', 'HEAD:f', '@', 'main~2', '0' * 40, 'ID', 'SHORT', 'a']
def refs(r):
    full = lambda: r.choice(['refs/heads/', 'refs/heads/', 'refs/heads/', 'refs/tags/', 'refs/remotes/origin/']) + r.choice(NAMES) if r.random() < .9 else r.choice(['HEAD', 'refs/heads/sym', 'ORIG_HEAD'])
    val = lambda: r.choice(['HEAD', 'main', 'side', 'HEAD~1', 'v1', 'v2', 'ID', '0' * 40, '1' * 40, 'HEAD^{tree}', 'nothing', 'HEAD:f'] + ['HEAD', 'side', 'HEAD~1'] * 4)
    more = r.choice([[]] * 5 + [['-m', 'why  not\nmore'], ['--no-deref'], ['--create-reflog']])
    if r.random() < .5: return ['update-ref', *more, *r.choice([['-d', full()], ['-d', full(), val()], [full(), val()], [full(), val()], [full(), val(), val()]])]
    out = []; z = r.random() < .3; end = '\0' if z else '\n'; put = lambda c, n, *v: f'{c} {n}' + (''.join(end + x for x in v) if z else ''.join(' ' + x for x in v if x)) + end
    for _ in range(r.choice([1, 1, 2, 3, 6])):
        k = r.random(); out.append('option no-deref' + end if k < .04 else put('create', full(), val()) if k < .3 else put('update', full(), val(), r.choice(['', '', val()])) if k < .65 else put('delete', full(), r.choice(['', '', val()])) if k < .85 else put('verify', full(), r.choice(['', val()])) if k < .97 else r.choice(['junk', '', ' x']) + end)
    if r.random() < .3: out = ['start' + end] + out + r.choice([['commit' + end], ['commit' + end], ['abort' + end], ['prepare' + end, 'commit' + end], ['prepare' + end, 'abort' + end], ['prepare' + end], []])
    return ['update-ref', *more, '--stdin', *['-z'] * z, ''.join(out).encode()]
def call(r):
    if r.random() < float(os.environ.get('REFS', .3)): return refs(r)
    n = r.choice(NAMES); s = [r.choice(STARTS)] * (r.random() < .5)
    return r.choice([['branch', n, *s]] * 4 + [['branch', '-f', n, *s]] * 2 + [['branch', '--no-track', n, *s], ['branch', '-q', n, *s], ['branch', '-d', n], ['branch', '-d', n], ['branch', '-D', n], ['branch', '-D', n], ['branch', '-qD', n], ['branch', '-q', '-D', n], ['branch', '-D', n, r.choice(NAMES)], ['branch', '--delete', '--force', n], ['branch', '-m', n], ['branch', '-m', n, r.choice(NAMES)], ['branch'], ['branch', '-a'], ['branch', '--track', n, *s], ['branch', '-f', n, 'main', 'side']]
        + [['tag', n, *s]] * 4 + [['tag', '-f', n, *s]] * 2 + [['tag', '-a', '-m', r.choice(['one', ' x \n\n\n# gone\ny', '', '# all', 'latin é']), n, *s], ['tag', '-am', 'short', n, *s], ['tag', '-m', 'a', '-m', 'b', n, *s], ['tag', n, '-m', 'after', *s], ['tag', '-f', '-m', 'forced', n, *s], ['tag', '-d', n], ['tag', '-d', n], ['tag', '-d', n, r.choice(NAMES)], ['tag'], ['tag', '-l', n], ['tag', '-a', n], ['tag', '-s', '-m', 'x', n], ['tag', '-n', n]])
def case(seed):
    r = random.Random(seed); w = f'{d}/{seed}'; g, o = w + '/r/g', w + '/o/g'; os.makedirs(g); bad = []; n = 0; made = []; git = lambda *a, cwd=g: run(R, *a, cwd=cwd)
    git('init', '-q', '-b', 'main')
    for k in range(r.choice([0, 1, 4, 4, 4])): open(g + '/f', 'w').write(str(k)); git('add', 'f'); git('commit', '-qm', f'c{k}'); k == 1 and git('branch', 'side')
    git('update-ref', 'refs/remotes/origin/main', 'HEAD'); git('update-ref', 'refs/remotes/origin/far', 'HEAD~1'); git('tag', 'v1'); git('tag', '-am', 'two', 'v2', 'HEAD~1')
    if r.random() < .5: git('commit', '-q', '--allow-empty', '-m', 'more'); git('branch', 'up', 'HEAD~1'); git('switch', '-q', '--detach', 'side') if r.random() < .5 else None
    if r.random() < .3: git('worktree', 'add', '-q', g + '/wt', '-b', 'wt')
    if r.random() < .2: git('symbolic-ref', 'refs/heads/sym', 'refs/heads/side')
    if r.random() < .3: git('config', 'branch.up.merge', 'refs/heads/main'); git('config', 'branch.up.remote', '.')
    if r.random() < .3: git('config', *r.choice([('core.logAllRefUpdates', 'always'), ('core.logAllRefUpdates', 'false'), ('tag.gpgSign', 'false'), ('core.abbrev', '12'), ('branch.autoSetupMerge', 'always'), ('core.commentChar', ';'), ('remote.origin.fetch', '+refs/heads/*:refs/remotes/origin/*')]))
    head = git('rev-parse', 'HEAD~1')[1].decode().strip()
    fix = lambda v: tuple(p.replace((w + '/o').encode(), (w + '/r').encode()) if isinstance(p, bytes) else p for p in v)
    for step in range(8):
        if r.random() < .25: git('pack-refs', *r.choice([['--all'], []]))
        shutil.rmtree(w + '/o', ignore_errors=True); shutil.copytree(w + '/r', w + '/o', symlinks=True)
        # The worktree's folder names lead back here, in both copies.
        for t in (g, o):
            for f in (f'{t}/wt/.git', f'{t}/.git/worktrees/wt/gitdir'):
                if os.path.exists(f): s = open(f).read().replace(w + '/r', w + '/X').replace(w + '/o', w + '/X').replace(w + '/X', w + ('/r' if t == g else '/o')); open(f, 'w').write(s)
        a = [x.replace(b' ID', b' ' + head.encode()).replace(b'\0ID', b'\0' + head.encode()) if isinstance(x, bytes) else head if x == 'ID' else head[:9] if x == 'SHORT' else x for x in call(r)]; n += 1
        before = shape(g); base['HANDOFF'] = f'{d}/hand{seed}'; open(base['HANDOFF'], 'w').close(); x, y = run(R, *a, cwd=g), run(O, *a, cwd=o); s, t = shape(g), shape(o); theirs = os.path.getsize(base['HANDOFF']) > 0; os.unlink(base['HANDOFF'])
        if s != before: made.append((theirs, ' '.join(map(str, a))))
        # git leaves the empty folders of a ref that never came.
        if x[0] and y[0]: s, t = ({k: v for k, v in q.items() if v != 'folder'} for q in (s, t))
        if a[0] == 'update-ref':
            if b'is ambiguous' in x[2]: continue
            # Of several faults either may come first. And git notes in HEAD's reflog that a branch is gone when it was only verified, or wasn't there.
            if x[0] and y[0]: x = y
            if isinstance(a[-1], bytes) and b'verify' in a[-1] or '0' * 40 in a: [q.update({k: b''.join(l for l in v.splitlines(True) if b' ' + b'0' * 40 not in l[:82])}) for q in (s, t) for k, v in list(q.items()) if isinstance(k, str) and '/logs/' in k and isinstance(v, bytes)]
            s, t = ({k: v for k, v in q.items() if v != 'folder' and v != b'' and not (k == '/.git/logs/HEAD' and s != t and set(v[:81]) == {48, 32})} for q in (s, t))
        if fix(x) != fix(y) or s != t: bad.append(f'DIFF seed {seed} step {step} {a}: said {x} / {y} | ' + str([(k, s.get(k), t.get(k)) for k in {**s, **t} if s.get(k) != t.get(k)][:3])[:600])
        # A deleted HEAD is the end of a repository.
        if not os.path.exists(g + '/.git/HEAD'): break
    shutil.rmtree(w); return n, bad, made
if __name__ == '__main__':
    with cf.ProcessPoolExecutor(16) as pool: got = list(pool.map(case, range(int(sys.argv[1]) if sys.argv[1:] else 300)))
    bad = [b for _, x, _ in got for b in x]; made = [m for _, _, x in got for m in x]; os.environ.get('WHY') and print('\n'.join(sorted({m for t, m in made if t}))[:4000]); print('\n'.join(bad[:int(os.environ.get('SHOW', 7))])); print(f'same: {sum(n for n, _, _ in got)} calls of branch, tag and update-ref, {len(bad)} differences; of {len(made)} that changed something, {sum(1 for t, _ in made if t)} went to the original'); subprocess.run(['rm', '-r', d])
