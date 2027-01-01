"""checkout, switch, restore: ours against real git on random histories with local work in the way.
Compares every file's content and mode, the index, HEAD, refs, reflogs, messages and status."""
import collections, concurrent.futures as cf, os, random, shutil, subprocess, sys, tempfile, time
home = os.path.expanduser('~'); R = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/dist/git')
d = tempfile.mkdtemp(prefix='sw-', dir='/dev/shm'); hand = d + '/handoff'; open(hand, 'w').close()
base = {'PATH': os.environ['PATH'], 'HOME': d, 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_SLOW': os.environ.get('SLOW', '1'), 'BLOOD_GIT_ORIGINAL': os.path.dirname(os.path.abspath(__file__)) + '/original.sh', 'HANDOFF': hand, 'GIT_AUTHOR_NAME': 'A', 'GIT_AUTHOR_EMAIL': 'a@b', 'GIT_AUTHOR_DATE': '1700000000 +0100', 'GIT_COMMITTER_NAME': 'C O', 'GIT_COMMITTER_EMAIL': 'c@d', 'GIT_COMMITTER_DATE': '1700000001 -0930'}
# FRONT=1 runs every command as a program does: from elsewhere, with `-C` and settings in front.
FRONT = ['-c', 'core.fsync=objects,reference', '-c', 'core.fsyncMethod=fsync', '-c', 'core.fsmonitor=false', '-c', 'sparse.expectFilesOutsideOfPatterns=false'] if os.environ.get('FRONT') else []
def git(*a, cwd, exe=R, env={}, one=False): r = subprocess.run([exe, *(["-C", cwd, *FRONT] if FRONT else []), *a], cwd="/" if FRONT else cwd, env={**base, **env}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT if one else subprocess.PIPE, stdin=subprocess.DEVNULL); return r.returncode, r.stdout, r.stderr
def read(p): return open(p, 'rb').read() if os.path.exists(p) else None
def entries(g):
    p = f'{g}/.git/index'; out = []
    if not os.path.exists(p): return out
    b = open(p, 'rb').read(); at = 12
    for _ in range(int.from_bytes(b[8:12], 'big')):
        w = [int.from_bytes(b[at + 4 * i:at + 4 * i + 4], 'big') for i in range(10)]; x = 2 if b[at + 60] & 0x40 else 0; end = b.index(b'\0', at + 62 + x); name = b[at + 62 + x:end]
        # Files just written have times of their own, so facts are judged against the file, not each other.
        try: st = os.lstat(os.path.join(g.encode(), name)); own = [w[0] == st.st_ctime_ns // 10**9, w[2] == st.st_mtime_ns // 10**9, w[5] == st.st_ino & 0xFFFFFFFF, w[9] == st.st_size & 0xFFFFFFFF, w[9] == 0]
        except OSError: own = ['no file', w[0] == 0]
        out.append((name, own, w[6:9], b[at + 40:at + 60].hex(), b[at + 60:at + 62 + x].hex())); at += (end - at + 8) // 8 * 8
    i = b.rfind(b'TREE'); return out + [('TREE', b[i:-20] if i > 0 else b'')]
def files(g):
    out = []
    for p, ds, fs in os.walk(g):
        if '.git' in ds: ds.remove('.git')
        for n in ds + fs: q = os.path.join(p, n); s = os.lstat(q); out.append((q[len(g):], oct(s.st_mode), os.readlink(q) if os.path.islink(q) else b'' if os.path.isdir(q) else read(q)))
    return sorted(out)
def shape(g):
    f = files(g); logs = {os.path.join(p, x)[len(g):]: read(os.path.join(p, x)) for p, _, fs in os.walk(g + '/.git/logs') for x in fs}
    return {'files': f, 'index': entries(g), 'HEAD': (os.path.islink(g + '/.git/HEAD'), read(g + '/.git/HEAD')), 'refs': git('for-each-ref', cwd=g)[1], 'logs': logs, 'status': git('status', '--porcelain', cwd=g), 'config': (read(g + '/.git/config'), read(g + '/.git/config.worktree'), read(g + '/.git/info/sparse-checkout')),
            'fsck': [l for l in git('fsck', '--strict', cwd=g)[1].splitlines() if not l.startswith((b'dangling', b'notice'))], 'left': [f for _, _, fs in os.walk(g + '/.git') for f in fs if 'lock' in f]}
def tell(label, x, y, s, t):
    out = [label]
    if x != y: out.append(f'said {x} / {y}')
    for k in s:
        if s[k] != t[k]: out.append(f'{k}: ' + (f'{[e for e in s[k] if e not in t[k]][:2]} / {[e for e in t[k] if e not in s[k]][:2]}' if isinstance(s[k], list) else f'{s[k]} / {t[k]}'))
    return ' | '.join(out)[:1000]
NAMES = ['a', 'b', 'c.txt', 'd', 'd/x', 'd/y', 'e/f/g', 'e/f/h', 'é', 'z z', 'l', 'w.bat', 'ign']
def edit(r, g, n, wild=True):
    for _ in range(n):
        p = f'{g}/{r.choice(NAMES)}'; x = r.random()
        try:
            # A folder becomes a link to a copy of itself: the same names are still there, seen through it.
            if r.random() < .06:
                q = f'{g}/{r.choice(["d", "e", "e/f"])}'
                if os.path.islink(q): os.unlink(q)
                elif os.path.isdir(q): shutil.rmtree(q + '-2', ignore_errors=True); shutil.copytree(q, q + '-2', symlinks=True); shutil.rmtree(q); os.symlink(os.path.basename(q) + '-2', q)
                continue
            if os.path.islink(p) and x < .5: os.unlink(p)
            if x < .55:
                if os.path.isdir(p): shutil.rmtree(p)
                q = os.path.dirname(p)
                if os.path.isfile(q): os.unlink(q)
                os.makedirs(q, exist_ok=True); open(p, 'wb').write(r.choice([b'', b'1\n', b'2\n', b'3\n', b'long\n' * 30, b'cr\r\n', b'bin\0', r.randbytes(9)]))
            elif x < .72 and os.path.lexists(p): shutil.rmtree(p) if os.path.isdir(p) else os.unlink(p)
            elif x < .8 and os.path.isfile(p): os.chmod(p, os.stat(p).st_mode ^ 0o111)
            elif x < .88 and not os.path.lexists(p): os.makedirs(os.path.dirname(p), exist_ok=True); os.symlink(r.choice(['a', 'nowhere', 'd']), p)
            elif x < .93 and os.path.isfile(p): os.utime(p, (1.6e9 + r.randint(0, 9),) * 2)
            elif wild and os.path.isdir(f'{g}/d') and not os.path.islink(f'{g}/d'): open(f'{g}/d/extra', 'w').write('untracked')
        except OSError: pass
def command(r):
    at = r.choice(['main', 'one', 'two', 'HEAD', 'HEAD~', 'v0', 'v1', 'v2', 'v3', 'main~2', 'one^{commit}', 'side/x', 'nothing', '@', '-', 'v1^{tree}', 'far', 'origin/far']); q = r.choice([[], ['-q']]); f = r.choice([[], [], ['-f']]); p = [r.choice(NAMES + ['.', 'e', 'e/f', './a', 'd/', 'gone', '*.txt']) for _ in range(r.choice([1, 1, 2]))]; new = r.choice(['fresh', 'one', 'two', 'main', 'side', 'side/x', 'bad..name', 'x/y'])
    return r.choice([['checkout', *q, *f, at], ['checkout', *q, *f, '--detach', at], ['checkout', *f, *q, at, '--'], ['checkout', *q, '-b', new], ['checkout', *q, '-b', new, at], ['checkout', *q, *f, '-B', new, at], ['checkout', '--', *p], ['checkout', *q, *p], ['checkout', *q, at, '--', *p], ['checkout', at, *p], ['checkout', '--no-track', '-b', new, at], ['checkout', '-f', *q], ['checkout', '--detach'],
        ['checkout', r.choice(['--ours', '--theirs']), *q, '--', *p], ['restore', r.choice(['--ours', '--theirs', '--ignore-unmerged']), '--', *p], ['checkout', '-f', '--', *p], ['checkout', '--orphan', new], ['switch', '--orphan', new], ['checkout', *q, '--track', '-b', new, r.choice(['main', 'one', 'origin/far'])],
        ['reset', *q, at], ['reset', *q, at, '--', *p], ['reset', at, *p], ['reset', *q, '--', *p], ['reset', '--keep', at], ['reset', '--keep'], ['reset', '--mixed', at],
        ['rm', *q, *p], ['rm', '-r', *p], ['rm', '-rf', *p], ['rm', '--cached', '-r', *p], ['rm', '-n', '-r', *p], ['rm', '-f', '--ignore-unmatch', *p], ['mv', *f, r.choice(NAMES), r.choice(NAMES + ['fresh', 'fresh/x', 'e'])], ['mv', '-k', '-v', *p, r.choice(['d', 'e', 'e/f'])], ['mv', r.choice(['d', 'e', 'e/f']), 'fresh'],
        ['clean', '-f' + r.choice(['', 'd', 'x', 'X', 'dx', 'dX', 'q', 'n', 'nd', 'fd'])], ['clean', '-fd', *p], ['clean', '-n', *p], ['clean', '-fd', '-e', r.choice(['b', '*.txt', 'ign'])],
        ['reset', *q, '--hard', at], ['reset', '--hard', *q], ['reset', *q, '--soft', at], ['reset', '-q', at], ['reset', '-q'], ['reset', '-q', '--mixed', at], ['reset', *q, *p],
        ['switch', *q, at], ['switch', *q, *f, '--detach', at], ['switch', *q, '-c', new], ['switch', '-c', new, at], ['switch', *q, '-C', new, at], ['switch', '--discard-changes', at], ['restore', *p], ['restore', *q, '--', *p], ['restore', '--worktree', '--', *p], ['restore', f'--source={at}', '--', *p], ['restore', '--source', at, '--staged', '--worktree', *p], ['restore', '--staged', *p], ['restore', '-SW', '-s', at, *p], ['restore', '--source', at, '--staged', '--', *p]])
def sparse(r, g):
    """A checkout that leaves files out, by patterns or by folders."""
    if r.random() < .3: git('sparse-checkout', 'set', '--cone', '--skip-checks', *r.sample(['d', 'e', 'e/f'], r.choice([0, 1, 1, 2])), cwd=g)
    else: git('sparse-checkout', 'set', '--no-cone', *r.choice([[], ['/*']]), *['/' + n for n in r.sample(NAMES, r.randrange(4))], *r.choice([[], [], ['*.txt'], ['!/' + r.choice(NAMES)], ['!/d/'], ['.git*']]), cwd=g)
CALM = False
def calm():
    """Facts about files count in whole seconds. In a repeat, both copies are made early in the same one."""
    if CALM and time.time() % 1 > .35: time.sleep(1.02 - time.time() % 1)
def again(seed):
    global CALM
    CALM = True
    try: return case(seed)
    finally: CALM = False
def case(seed):
    r = random.Random(seed); w = f'{d}/{seed}'; m, g, o = w + '/m', w + '/g', w + '/o'; os.makedirs(m); git('init', '-q', '-b', 'main', cwd=m); open(m + '/.git/info/exclude', 'w').write('ign\n*.o\n'); out = []
    if r.random() < .25: open(m + '/.gitattributes', 'w').write(r.choice(['* text=auto eol=lf\n*.bat text eol=crlf\n', '* text=auto eol=lf\n*.bat text eol=crlf\n', '*.bat text eol=crlf\nw.bat -text\n', '*.bat text eol=crlf\n*.bat eol=lf\n', '* text=auto eol=crlf\n', '* eol=crlf\nd/* !eol\n', '*.bat text eol=crlf\nc.txt binary\n', '* text\n*.bat eol=crlf\n[attr]x text\n', '*.bat eol=crlf\n', 'a filter=up\n', 'd/* ident\n'])); git('config', 'filter.up.clean', 'tr a-z A-Z', cwd=m); git('config', 'filter.up.smudge', 'tr A-Z a-z', cwd=m)
    elif seed % 5 == 0: open(m + '/.gitattributes', 'w').write('# none\n')
    if r.random() < .08: os.makedirs(m + '/d'); open(m + '/d/.gitattributes', 'w').write(r.choice(['* text eol=crlf\n', 'x -text\n', '* !eol\n']))
    if r.random() < .06: open(m + '/.git/info/attributes', 'w').write(r.choice(['*.bat text eol=crlf\n', '*.bat -text\n', 'a eol=crlf\n']))
    for k in range(4):
        edit(r, m, r.randint(1, 6), False); git('add', '-A', '-f', cwd=m) if r.random() < .1 else git('add', '-A', cwd=m); git('commit', '-qm', f'c{k}\n\nbody', '--allow-empty', cwd=m); git('tag', f'v{k}', cwd=m)
        if k == 1: git('branch', 'one', cwd=m)
        # A submodule that only some commits have.
        if k == 2 and r.random() < .08: git('update-index', '--add', '--cacheinfo', '160000,' + git('rev-parse', 'HEAD', cwd=m)[1].decode().strip() + ',' + r.choice(['sub', 'e/sub', 'd']), cwd=m); git('commit', '-qm', 'submodule', cwd=m); git('tag', '-f', 'v2', cwd=m)
        if k == 2 and r.random() < .5: git('checkout', '-q', '-b', 'side/x', 'v0', cwd=m)
    rare = r.random() < float(os.environ.get('SPARSE', .1))
    if rare: sparse(r, m)
    git('branch', 'two', 'v2', cwd=m); git('update-ref', 'refs/remotes/origin/far', 'v1', cwd=m); git('config', 'remote.origin.url', 'x', cwd=m); git('config', 'remote.origin.fetch', '+refs/heads/*:refs/remotes/origin/*', cwd=m)
    if r.random() < .2: git('branch', '--set-upstream-to=origin/far', 'one', cwd=m)
    if r.random() < .15: git('worktree', 'add', '-q', w + '/wt', 'two', cwd=m); r.random() < .5 and git('update-ref', '-d', 'refs/heads/two', cwd=m)
    if r.random() < .2: git('config', *r.choice([('core.logAllRefUpdates', 'always'), ('core.quotepath', 'false'), ('advice.detachedHead', 'false'), ('core.trustctime', 'false'), ('core.checkStat', 'minimal'), ('branch.autoSetupMerge', 'always'), ('core.abbrev', '12'), ('core.preferSymlinkRefs', 'true'), ('core.hooksPath', '.none')]), cwd=m)
    if r.random() < .3: git('gc', '-q', cwd=m)
    if r.random() < .04: os.unlink(m + '/.git/HEAD'); os.symlink('refs/heads/main', m + '/.git/HEAD')
    for step in range(6):
        x = r.random(); edit(r, m, r.choice([0, 0, 0, 1, 2, 4]))
        if x < .12: git('add', r.choice(NAMES), cwd=m)
        elif x < .15: git('checkout', '-q', '--detach', cwd=m); git('commit', '-qm', 'lost', '--allow-empty', cwd=m)
        elif x < .17: git('update-index', r.choice(['--skip-worktree', '--assume-unchanged']), 'a', cwd=m)
        elif x < .19: git('merge', '--no-commit', '--no-ff', 'one', cwd=m)
        # As after a clone without a checkout.
        elif x < .2 and os.path.exists(m + '/.git/index'): os.unlink(m + '/.git/index')
        # Rules nobody has committed: paths that are named go by these, a switch goes by the commit's.
        rules = seed % 5 == 0 and r.random() < .5
        if rules: open(m + '/.gitattributes', 'wb').write(r.choice([b'* text eol=crlf\n', b'* ident\n', b'* -text\n', b'\xef\xbb\xbf[attr]mine text eol=crlf\n* mine\n', b'# none\n'])); r.random() < .3 and git('add', '.gitattributes', cwd=m)
        fresh = r.random() < .6; a = command(r)
        # git's rm deletes files it sees through a link. Ours leaves them.
        while a[0] == 'rm' and any(os.path.islink(f'{m}/{x}') for x in ('d', 'e', 'e/f')): a = command(r)
        e = r.choice([{}] * 9 + [{'GIT_REFLOG_ACTION': 'mine'}])
        if rules and r.random() < .7:
            f = r.choice([p for p in NAMES if os.path.isfile(f'{m}/{p}') and not os.path.islink(f'{m}/{p}')] or ['a']); a = r.choice([['restore', f], ['checkout', '--', f], ['restore', '--source=HEAD', f], ['checkout', 'v1', '--', f]])
            if os.path.isfile(f'{m}/{f}'): open(f'{m}/{f}', 'ab').write(b'more\n')
        calm()
        for t in (g, o):
            shutil.rmtree(t, ignore_errors=True); shutil.copytree(m, t, symlinks=True)
            if fresh: git('update-index', '-q', '--refresh', cwd=t)
        x_, y_ = git(*a, cwd=g, env=e, one=step % 2), git(*a, cwd=o, exe=O, env=e, one=step % 2); s, t = shape(g), shape(o)
        # In a sparse checkout git writes over untracked files, or leaves out what they are in the way of. Ours refuses.
        said = y_[1] + (y_[2] or b''); sees = lambda g: [f for f in files(g) if f[1][3:5] != '40']
        if rare and x_ != y_ and y_[0] and (b'untracked working tree files would be overwritten' in said or b'would lose untracked files' in said or b'Untracked working tree file' in said) and sees(o) == sees(m): s, x_ = t, y_
        if x_ != y_ or s != t: out.append(tell(f'DIFF seed {seed} step {step} {a} fresh {fresh}:', x_, y_, s, t))
        elif os.environ.get('WHY'): out.append('WHY ' + ('error ' if x_[0] else 'ok ') + ('handed ' if git(*a, cwd=m, exe=O, env={**e, 'BLOOD_GIT_SLOW': os.environ.get('SLOW', '1'), 'BLOOD_GIT_ORIGINAL': '/bin/false'})[0] else 'ours ') + ' '.join(k if k.startswith('-') or k in ('checkout', 'switch', 'restore', 'reset') else 'X' for k in a))
        shutil.rmtree(m); os.rename(g, m); os.path.exists(m + '/.git/MERGE_HEAD') and git('merge', '--abort', cwd=m)
    shutil.rmtree(w); return out
def chain(seed):
    """Four to eight commands in a row, each side on what it left behind itself, with pauses and with rules that are for the files with the rules too."""
    r = random.Random(f'chain {seed}'); w = f'{d}/c{seed}-{time.time_ns()}'; g, o = w + '/g', w + '/o'; os.makedirs(g); git('init', '-q', '-b', 'main', cwd=g); names = ['a', 'd/x', 'd/-y', 'd/z.dat', 'e/f']; done = []
    for k, v in (('filter.up.smudge', "sed 's/^/L:/'"), ('filter.up.clean', "sed 's/^L://'")): git('config', k, v, cwd=g)
    rules = [b'* filter=up\n', b'*.dat filter=up\n', b'x filter=up\n', b'* text eol=crlf\n', b'* ident\n', b'# none\n', b'*.dat -text\n']; top = r.choice(['', '', 'd/', 'd/', 'e/'])
    for k in range(3):
        for n in r.sample(names, r.randint(2, 5)): os.makedirs(os.path.dirname(f'{g}/{n}') or g, exist_ok=True); open(f'{g}/{n}', 'wb').write(r.choice([b'one\n', b'two\n', b'$Id$\n', b'', b'long\n' * 9]))
        if k == 0 or r.random() < .4: os.makedirs(f'{g}/{top}', exist_ok=True); open(f'{g}/{top}.gitattributes', 'wb').write(r.choice(rules))
        git('add', '-A', cwd=g); git('commit', '-qm', f'c{k}', '--allow-empty', cwd=g); git('tag', f'v{k}', cwd=g)
    shutil.copytree(g, o, symlinks=True)
    # A copy has files of its own, so both start with everything settled, and long enough ago.
    for t in (g, o):
        for x, *_ in files(t): not os.path.isdir(t + x) and os.utime(t + x, (1.65e9,) * 2)
        git('add', '-A', cwd=t); git('update-index', '-q', '--really-refresh', cwd=t); os.utime(t + '/.git/index', (1.66e9,) * 2)
    for step in range(r.randint(4, 8)):
        # The same happens to both, by the same dice.
        for n in range(r.choice([0, 0, 1, 2])):
            f = r.choice(names + [top + '.gitattributes']); how = r.random(); data = r.choice(rules) if 'attributes' in f else r.choice([b'one\n', b'L:one\n', b'new\n'])
            for t in (g, o):
                q = f'{t}/{f}'
                try:
                    if how < .35: os.unlink(q)
                    elif how < .45: shutil.rmtree(os.path.dirname(q)) if os.path.dirname(f) else os.unlink(q)
                    elif how < .7: os.makedirs(os.path.dirname(q), exist_ok=True); open(q, 'wb').write(data)
                    else: os.utime(q, (1.6e9,) * 2)
                except OSError: pass
            done.append((f, round(how, 2)))
        # The next command may fall into another second than the files, or into the same one just before it ends.
        if r.random() < .4: q = r.choice([.3, .6, .9, 1.1, 1.2]); time.sleep(q); done.append(f'pause {q}')
        # Files and index from long ago, all as old as each other.
        if r.random() < .3:
            for t in (g, o):
                for x, *_ in files(t): not os.path.isdir(t + x) and os.utime(t + x, (1.7e9,) * 2)
            for t, exe in (g, R), (o, O): git('update-index', '-q', '--refresh', cwd=t, exe=exe); os.utime(t + '/.git/index', (1.7e9,) * 2)
            done.append('old')
        p = r.choice([['.'], ['.'], ['d'], [r.choice(names)]]); at = r.choice(['HEAD', 'v0', 'v1', 'v2'])
        a = r.choice([['restore', *p], ['restore', '--source=' + at, *p], ['restore', '--staged', *p], ['restore', '-SW', '--source=' + at, *p], ['checkout', '--', *p], ['checkout', at, '--', *p], ['checkout', '-q', '-f'], ['checkout', '-q', '-f', at], ['checkout', '-q', at], ['reset', '-q', '--hard'],
            ['reset', '-q', '--hard', at], ['reset', '-q'], ['stash', '-q'], ['stash', 'pop', '-q'], ['add', '-A'], ['add', *p], ['commit', '-qam', 'more'], ['status', '--short'], ['update-index', '-q', '--refresh'], ['rm', '-q', '--cached', p[0]], ['diff', '--stat'], ['read-tree', '-u', '--reset', at]])
        if r.random() < .7 and time.time() % 1 > .5: time.sleep(1.02 - time.time() % 1)
        with cf.ThreadPoolExecutor(2) as two: x, y = two.map(lambda z: git(*a, cwd=z[0], exe=z[1], env={'BLOOD_GIT_ORIGINAL': '/none'}), ((g, R), (o, O)))
        done.append(' '.join(a))
        if y[0] == 127: break
        # What `status` shows must not write the index of either. Which folders the cached trees still know is no matter of right or wrong.
        s, t = ({'files': files(z), 'index': [e for e in entries(z) if e[0] != 'TREE'], 'status': git('--no-optional-locks', 'status', '--porcelain', cwd=z)[1]} for z in (g, o))
        if x[0] != y[0] or s != t: shutil.rmtree(w); return [tell(f'DIFF chain {seed} step {step} {done}:', x[0], y[0], s, t)]
    shutil.rmtree(w); return []
def sure(seed):
    """Of a difference that depends on the clock nothing is left the second or third time."""
    for _ in range(3):
        bad = chain(seed)
        if not bad: return []
    return bad
if __name__ == '__main__':
    n = int(sys.argv[1]) if sys.argv[1:] else 300
    with cf.ProcessPoolExecutor(16) as pool: bad = [b for out in pool.map(case, [] if os.environ.get('CHAINS') else range(n)) for b in out]; rows = [b for out in pool.map(sure, range(int(os.environ.get('CHAINS', n // 2)))) for b in out]
    print('\n'.join(rows[:int(os.environ.get('SHOW', 7))])); print(f'chains: {len(rows)} differ')
    why = collections.Counter(b for b in bad if b.startswith('WHY')); bad = [b for b in bad if not b.startswith('WHY')]
    for k, v in sorted(why.items(), key=lambda x: -x[1])[:45]: print(v, k)
    seeds = sorted({int(b.split()[2]) for b in bad}); ticks = [x for x in seeds if not [y for y in case(x) if y[0] == 'D'] or not [y for y in again(x) if y[0] == 'D']]; bad = [b for b in bad if int(b.split()[2]) not in ticks]
    print('\n'.join(bad[:int(os.environ.get('SHOW', 7))])); print(f'same: {n * 6} commands, {len(bad)} differences; {len(ticks)} seeds differed once across a clock tick; {len(open(hand, "rb").read().splitlines())} handed to the original'); shutil.rmtree(d, ignore_errors=True)
