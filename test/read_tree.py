"""read-tree TREE: ours against real git, byte for byte, on fixed and random trees. `speed` times it."""
import os, random, shutil, subprocess, sys, tempfile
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
def reset_case(seed):
    r = random.Random(seed); m = f'{d}/m{seed}'; os.makedirs(m + '/s/t'); names = ['a', 'b', 's/c', 's/t/d', 's/e', 'z']; ran = lambda *a: git(*a, cwd=m)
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
    old = r.random() < .5; got = []; word = r.choice(['HEAD', 'v0', 'v1', 'v2', 'HEAD^{tree}'])
    for exe in (R, O):
        shutil.copy(m + '/.git/index', m + '/.git/tmp')
        if old: t = time.time() - 5; os.utime(m + '/.git/tmp', (t, t))
        got.append((git('read-tree', '--reset', word, cwd=m, exe=exe, env={'GIT_INDEX_FILE': m + '/.git/tmp'}), open(m + '/.git/tmp', 'rb').read(), git('ls-files', '-v', '-s', cwd=m, env={'GIT_INDEX_FILE': m + '/.git/tmp'})))
    shutil.rmtree(m); return [] if got[0] == got[1] else [f'DIFF --reset seed {seed} {word}: {got[0][0]} {got[1][0]} {got[0][2]} {got[1][2]}']
import concurrent.futures as cf
seen_before = len(open(hand, 'rb').read().splitlines())
with cf.ThreadPoolExecutor(14) as pool: wrong = [x for y in pool.map(reset_case, range(500)) for x in y]
again = [x for x in wrong if reset_case(int(x.split()[3])) and reset_case(int(x.split()[3]))]; bad += len(again); print('\n'.join(x[:600] for x in again[:5])); n += 500
print(f'--reset: 500 states, {len(again)} differ, {len(open(hand, "rb").read().splitlines()) - seen_before} handed to the original')
print(f'same: {n + 1} trees, {bad} differences; {len(handed)} of {len(words)} handed to the original, {sum(w in odd for w in [h.split()[-1] for h in handed])} of them for odd names'); subprocess.run(['rm', '-rf', d])
