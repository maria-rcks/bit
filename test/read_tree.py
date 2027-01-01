"""read-tree TREE and update-index: ours against real git, byte for byte, on fixed and random trees and states. Also every way a path can be a file in one tree and a folder in another. `speed` times the first."""
import os, random, re, shutil, subprocess, sys, tempfile
home = os.path.expanduser('~'); R = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/dist/git')
d = tempfile.mkdtemp(prefix='rt-', dir='/dev/shm'); hand = d + '/handoff'; open(hand, 'w').close()
base = {'PATH': os.environ['PATH'], 'HOME': d, 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_ORIGINAL': os.path.dirname(os.path.abspath(__file__)) + '/original.sh', 'HANDOFF': hand,
        **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'), ('DATE', '1700000000 +0000'))}}
def git(*a, cwd, exe=R, env={}, inp=None): r = subprocess.run([exe, *a], cwd=cwd, env={**base, **env}, input=inp, capture_output=True); return r.returncode, r.stdout, r.stderr
g = d + '/g'; os.mkdir(g); git('init', '-q', '-b', 'main', cwd=g); os.makedirs(g + '/sub/x')
if sys.argv[1:] == ['speed']:
    for i in range(200):
        os.mkdir(f'{g}/d{i}')
        for j in range(100): open(f'{g}/d{i}/some-file-name-{j}.ts', 'w').write(f'{i}.{j}')
    git('add', '-A', cwd=g); git('commit', '-qm', 'big', cwd=g)
    for packed in (False, True):
        if packed: git('gc', '-q', cwd=g)
        for exe in (R, O):
            r = subprocess.run(['hyperfine', '-N', '-w', '5', '-r', '60', f'{exe} read-tree HEAD'], cwd=g, env={**base, 'GIT_INDEX_FILE': d + '/t'}, capture_output=True, text=True)
            print('packed' if packed else 'loose ', os.path.basename(exe), next(l for l in r.stdout.splitlines() if 'Time' in l).strip())
    shutil.rmtree(d); sys.exit()
blob = git('hash-object', '-w', '--stdin', cwd=g, inp=b'x')[1].decode().strip()
def mktree(items): return git('mktree', '-z', cwd=g, inp=b''.join(f'{m} {k} {i}\t'.encode() + n + b'\0' for m, k, i, n in items))[1].decode().strip()
f = lambda n, m='100644': (m, 'blob', blob, n); sub = lambda n, t: ('040000', 'tree', t, n); leaf = mktree([f(b'f'), f(b'run', '100755')]); c = git('commit-tree', leaf, '-m', 'c', cwd=g)[1].decode().strip(); git('tag', 't', c, cwd=g); git('tag', '-am', 'x', 'ann', c, cwd=g)
trees = [leaf, mktree([]), mktree([sub(b'a', leaf), f(b'a.b'), f(b'a0'), sub(b'a-b', leaf)]), mktree([f(b'l', '120000'), ('160000', 'commit', c, b'mod'), sub(b'long' * 50, leaf)]), mktree([f('é'.encode()), f(b'tab\tand "quote"'), f(b'\xff\xfe')]), mktree([sub(b'bb', leaf), sub(b'a', leaf), sub(b'ccc', leaf), sub(b'b', leaf)])]
odd = [mktree([f(n)]) for n in (b'.git', b'.GIT', b'..', b'.', b'git~1', b'a\\b', b'c:d', b'.git ', b'.git.', b'.gitx', '.g\u200cit'.encode(), b'.gitmodules')] + [mktree([f(b'.gitmodules', '120000')]), mktree([sub(b'.git', leaf)]), mktree([sub(b'empty', trees[1]), f(b'z')])]
git('hash-object', '-w', '--stdin', '-t', 'tree', '--literally', cwd=g, inp=b'100644 bar\0' + bytes(20)); odd.append(git('hash-object', '-w', '--stdin', '-t', 'tree', '--literally', cwd=g, inp=b'100644 bar\0' + bytes(20))[1].decode().strip())
random.seed(5)
def grow(depth):
    items = {}
    for _ in range(random.randint(1, 7)):
        n = bytes(random.choice(b'ab-.0z') for _ in range(random.randint(1, 4)))
        if n in (b'.', b'..'): continue
        items[n] = sub(n, grow(depth - 1)) if depth and random.random() < .5 else f(n, random.choice(['100644', '100755', '120000']))
    return mktree(items.values()) if items else leaf
trees += [grow(4) for _ in range(150)]; words = trees + odd + ['t', 't^{tree}', 'main', 'ann', c, c[:8], 'nothing', '1' * 40, blob]
bad = n = 0
def index(p): return open(p, 'rb').read() if os.path.exists(p) else None
def both(word, env={}, cwd='', at=None):
    global bad, n; n += 1; got = []
    for exe in (R, O):
        p = at or g + '/.git/index'
        if os.path.exists(p): os.unlink(p)
        r = git('read-tree', word, cwd=g + cwd, exe=exe, env=env); got.append((r, index(p)))
    if got[0] != got[1]: bad += 1; print('DIFF', word, env, cwd, got[0][0], got[1][0], got[0][1] and got[0][1][:80], got[1][1] and got[1][1][:80])
for w in words: both(w)
handed = [l.decode() for l in open(hand, 'rb').read().splitlines()]
both(trees[2], cwd='/sub/x'); both(trees[2], {'GIT_INDEX_FILE': d + '/tmp-index'}, at=d + '/tmp-index'); both(trees[3], {'GIT_INDEX_FILE': '.git/tmp-index'}, at=g + '/.git/tmp-index'); both(trees[2], {'GIT_INDEX_FILE': 'x-index'}, '/sub', at=g + '/x-index')
git('gc', '-q', cwd=g); [both(w) for w in trees[:60]]
open(g + '/.git/index.lock', 'w').close(); a, b = [git('read-tree', 't', cwd=g, exe=e) for e in (R, O)]; bad += a != b; os.unlink(g + '/.git/index.lock')
# --reset on a used index: staged and unstaged edits, removals, conflicts, flags, old and young files.
import time
def reset_case(seed, calls=None):
    r = random.Random(seed); m = f'{d}/m{calls and "u"}{seed}'; os.makedirs(m + '/s/t'); names = ['a', 'b', 's/c', 's/t/d', 's/e', 'z']; ran = lambda *a: git(*a, cwd=m)
    ran('init', '-q', '-b', 'main')
    for k in range(3):
        os.makedirs(m + '/s/t', exist_ok=True)
        for f_ in names:
            if r.random() < .7: open(f'{m}/{f_}', 'w').write(str(r.randint(0, 3)) * r.randint(0, 3))
            elif os.path.exists(f'{m}/{f_}'): os.unlink(f'{m}/{f_}')
        ran('add', '-A'); ran('commit', '-qm', str(k), '--allow-empty'); ran('tag', f'v{k}')
    if r.random() < .3: ran('checkout', '-q', '-b', 'o', 'v0'); open(m + '/a', 'w').write('theirs' + str(seed)); ran('add', 'a'); ran('commit', '-qm', 'o'); ran('checkout', '-q', 'main'); open(m + '/a', 'w').write('ours'); ran('add', 'a'); ran('commit', '-qm', 'p'); ran('merge', 'o')
    os.makedirs(m + '/s/t', exist_ok=True)
    for f_ in names:
        x = r.random()
        if x < .2: open(f'{m}/{f_}', 'w').write(str(r.randint(0, 3)))
        elif x < .35: open(f'{m}/{f_}', 'w').write('st'); ran('add', f_)
        elif x < .42: ran('update-index', '--assume-unchanged', f_)
        elif x < .49: ran('update-index', '--skip-worktree', f_)
        elif x < .52: open(f'{m}/{f_}n', 'w').write('n'); ran('add', '-N', f_ + 'n')
    if r.random() < .3: ran('update-index', '--index-version', '4')
    if calls: bad = calls(r, m, names, seed); shutil.rmtree(m); return bad
    old = r.random() < .5; got = []; word = r.choice(['HEAD', 'v0', 'v1', 'v2', 'HEAD^{tree}'])
    for exe in (R, O):
        shutil.copy(m + '/.git/index', m + '/.git/tmp')
        if old: t = time.time() - 5; os.utime(m + '/.git/tmp', (t, t))
        got.append((git('read-tree', '--reset', word, cwd=m, exe=exe, env={'GIT_INDEX_FILE': m + '/.git/tmp'}), open(m + '/.git/tmp', 'rb').read(), git('ls-files', '-v', '-s', cwd=m, env={'GIT_INDEX_FILE': m + '/.git/tmp'})))
    shutil.rmtree(m); return [] if got[0] == got[1] else [f'DIFF --reset seed {seed} {word}: {got[0][0]} {got[1][0]} {got[0][2]} {got[1][2]}']
def update(r, m, names, seed):
    """Some calls of update-index in a row, each on what the last one left."""
    bad = []; ids = [git('hash-object', '-w', '--stdin', cwd=m, inp=str(k).encode())[1].decode().strip() for k in range(3)] + ['1' * 40]; more = names + ['s', 's/t', 'a/x', 'new', 's/new', 'n/e/w', 'nothere', 'é', 'b c']
    if r.random() < .3: open(m + '/new', 'w').write('n'); open(m + '/é', 'w').write('e'); os.path.lexists(m + '/b c') or os.symlink('a', m + '/b c')
    for step in range(5):
        a = []; inp = b''; x = r.random(); mode = lambda: r.choice(['100644'] * 5 + ['100755', '100755', '120000', '160000', '100600', '644'])
        a += [o for o, k in (('--add', .6), ('--replace', .2), ('--remove', .3), ('--verbose', .2), ('-q', .1)) if r.random() < k]
        if x < .35:
            for _ in range(r.choice([1, 1, 2, 4])): i = [mode(), r.choice(ids), r.choice(more)]; a += ['--cacheinfo'] + (i if r.random() < .4 else [','.join(i)])
        elif x < .55:
            nul = r.random() < .3; a += ['-z'] * nul + ['--index-info']
            for _ in range(r.choice([1, 2, 5, 30])):
                q = r.choice(more); q = '"' + q.replace('é', '\\303\\251') + '"' if not nul and r.random() < .3 else q; y = r.random()
                inp += (f'0 {"0" * 40}\t{q}' if y < .25 else f'{mode()} blob {r.choice(ids)}\t{q}' if y < .45 else f'{mode()} {r.choice(ids)} {r.randint(0, 3)}\t{q}' if y < .6 else f'{mode()} {r.choice(ids)}\t{q}' if y < .99 else 'junk').encode() + (b'\0' if nul else b'\n')
        elif x < .65: a += r.choice([['--refresh'], ['-q', '--refresh'], ['--ignore-missing', '--refresh'], ['--refresh', '--force-write-index']])
        else:
            a += r.choice([[]] * 5 + [['--force-remove'], ['--force-remove'], ['--chmod=+x'], ['--chmod=-x'], ['--skip-worktree'], ['--no-skip-worktree'], ['--assume-unchanged'], ['--no-assume-unchanged']]); some = r.choices(more, k=r.choice([1, 1, 2, 5]))
            if r.random() < .4: nul = r.random() < .5; a += ['-z'] * nul + ['--stdin']; inp = b''.join(q.encode() + (b'\0' if nul else b'\n') for q in some)
            else: a += some
        at = '/s' if r.random() < .15 and os.path.isdir(m + '/s') else ''; old = r.random() < .5; got = []; t = m + '/.git/tmp'; when = time.time() - 5 * old
        for exe in (R, O):
            shutil.copy(m + '/.git/index', t)
            os.utime(t, (when, when))
            ran = git('update-index', *a, cwd=m + at, exe=exe, env={'GIT_INDEX_FILE': t}, inp=inp); left = index(t) == index(m + '/.git/index') and abs(os.stat(t).st_mtime - when) < .001; got.append((ran, git('ls-files', '-v', '-s', '--debug', cwd=m, env={'GIT_INDEX_FILE': t}), git('write-tree', '--missing-ok', cwd=m, env={'GIT_INDEX_FILE': t})))
            shutil.copy(t, m + f'/.git/tmp.{exe == O}')
        # git also writes an index that nothing changed in, and marks files as doubtful by a size of 0. One that we left alone, with its old time, says the same.
        if left: got = [(*g[:1], tuple(re.sub(rb'size: \d+', b'', x) if isinstance(x, bytes) else x for x in g[1]), *g[2:]) for g in got]
        if got[0] != got[1]: bad.append(f'DIFF update seed {seed} {step} {a} {inp[:300]} {at}: ' + (f'{got[0][0]} {got[1][0]}' if got[0][0] != got[1][0] else ' '.join(str([(x, y) for x, y in zip(p[1].splitlines(), q[1].splitlines()) if x != y][:4]) for p, q in zip(got[0][1:], got[1][1:])))); break
        shutil.copy(m + '/.git/tmp.False', m + '/.git/index')
    return bad
import concurrent.futures as cf
seen_before = len(open(hand, 'rb').read().splitlines())
with cf.ThreadPoolExecutor(14) as pool: wrong = [x for y in pool.map(reset_case, range(500)) for x in y]
again = [x for x in wrong if reset_case(int(x.split()[3])) and reset_case(int(x.split()[3]))]; bad += len(again); print('\n'.join(x[:600] for x in again[:5])); n += 500
handed_before = len(open(hand, 'rb').read().splitlines())
with cf.ThreadPoolExecutor(14) as pool: wrong = [x for y in pool.map(lambda k: reset_case(k, update), range(int(os.environ.get('FROM', 0)), int(os.environ.get('N', 700)))) for x in y]
bad += len(wrong); print('\n'.join(x[:900] for x in wrong[:int(os.environ.get('SHOW', 5))])); n += 700
print(f'update-index: {len(wrong)} differ, {len([l for l in open(hand, "rb").read().splitlines()[handed_before:] if l.split()[0] == b"update-index"])} handed to the original')
print(f'--reset: 500 states, {len(again)} differ, {handed_before - seen_before} handed to the original')
# A path and one below it, in every combination over one, two and three trees: nothing, two contents of the file, two of the folder. With no index, each
# of them in the index, and files that aren't as the index has them. Then the commands that merge, over the same trees.
import itertools
KINDS = {'-': {}, 'x': {'p': 'x\n'}, 'y': {'p': 'y\n'}, 'X': {'p/p': 'x\n'}, 'Y': {'p/p': 'y\n'}, 'Z': {'p/p': 'x\n', 'p/q': 'z\n'}}; few = '-xyXY'; store = d + '/kinds'; os.mkdir(store); git('init', '-q', cwd=store)
def lay(w, k):
    for n_ in os.listdir(w):
        if n_ != '.git': (shutil.rmtree if os.path.isdir(f'{w}/{n_}') else os.unlink)(f'{w}/{n_}')
    for n_, text in {**KINDS[k], 'keep': 'k\n'}.items(): os.makedirs(os.path.dirname(f'{w}/{n_}'), exist_ok=True); open(f'{w}/{n_}', 'w').write(text)
tree_of = {}
for k in KINDS: lay(store, k); git('add', '-A', cwd=store); tree_of[k] = git('write-tree', cwd=store)[1].decode().strip()
made = lambda k, *up: git('commit-tree', tree_of[k], '-m', k, *[x for u in up for x in ('-p', u)], cwd=store)[1].decode().strip()
roots = {k: made(k) for k in few}; tips = {(o, k): made(k, roots[o]) for o in few for k in few}
def clash(job):
    what, ks, state, files = job; got = []
    for exe in (R, O):
        w = tempfile.mkdtemp(dir=d); ran = lambda *a: git(*a, cwd=w); ran('init', '-q', '-b', 'main'); open(w + '/.git/objects/info/alternates', 'w').write(store + '/.git/objects\n')
        if what[0] == 'read-tree':
            if state != 'none': lay(w, files); ran('read-tree', tree_of[state]); ran('update-index', '-q', '--refresh')
            a = [*what, *[tree_of[k] for k in ks]]
        else:
            for n_, c_ in (('main', tips[ks[0], ks[1]]), ('b', tips[ks[0], ks[2]]), ('o', roots[ks[0]])): ran('update-ref', 'refs/heads/' + n_, c_)
            ran('reset', '-q', '--hard'); a = what
            if what[0] == 'stash': ran('checkout', '-qf', roots[ks[0]]); lay(w, ks[2]); ran('add', '-A'); ran('stash', '-q'); ran('checkout', '-qf', 'main')
            if '-m' in what: ran('checkout', '-qf', 'o'); lay(w, ks[1]); state == 'staged' and ran('add', '-A')
        r = git(*a, cwd=w, exe=exe); there = sorted((os.path.relpath(f'{x}/{n_}', w), open(f'{x}/{n_}').read()) for x, _, ns in os.walk(w) if '/.git' not in x for n_ in ns)
        got.append((r[0], r[1] if what[0] == 'merge-tree' else b'', ran('ls-files', '-s')[1], there, ran('log', '--format=%s %T', '-3')[1], ran('stash', 'list')[1])); shutil.rmtree(w)
    return [] if got[0] == got[1] else [f'DIFF {what} {"".join(ks)} index {state} files {files}: {got[0]} / {got[1]}']
jobs = []
for k in (1, 2, 3):
    for ks in itertools.product(few + 'Z' * (k < 3), repeat=k):
        for a in (['-m'], ['-m', '-u'], ['-m', '--aggressive'], ['-m', '-i'], ['--reset'], ['--reset', '-u'], ['-m', '-u', '--aggressive'], ['-n', '-m']): jobs += [(['read-tree', *a], ks, s_, s_) for s_ in ['none', *few]]
        for a in (['-m'], ['-m', '-u'], ['--reset', '-u']): jobs += [(['read-tree', *a], ks, ks[max(k - 2, 0)], w) for w in few if w != ks[max(k - 2, 0)]]
for ks in itertools.product(few, repeat=3):
    jobs += [(a, ks, '', '') for a in (['merge', '-q', '--no-edit', 'b'], ['merge', '-q', '--squash', 'b'], ['cherry-pick', 'b'], ['revert', '--no-edit', 'b'], ['rebase', '-q', 'b'], ['stash', 'apply', '-q'], ['stash', 'pop', '-q', '--index'], ['merge-tree', '--write-tree', 'main', 'b'], ['reset', '-q', '--keep', 'b'], ['checkout', '-q', 'b'], ['checkout', '-q', '-m', 'b'])] + [(['checkout', '-q', '-m', 'b'], ks, 'staged', '')]
with cf.ThreadPoolExecutor(14) as pool: wrong = [x for y in pool.map(clash, jobs) for x in y]
bad += len(wrong); n += len(jobs); print('\n'.join(x[:900] for x in wrong[:int(os.environ.get('SHOW', 5))])); print(f'a file here and a folder there: {len(jobs)} calls, {len(wrong)} differ')
print(f'same: {n + 1} trees, {bad} differences; {len(handed)} of {len(words)} handed to the original, {sum(w in odd for w in [h.split()[-1] for h in handed])} of them for odd names'); subprocess.run(['rm', '-rf', d])
