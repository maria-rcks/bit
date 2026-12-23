"""commit-tree: ours against real git, on fixed cases and random messages. Prints differences."""
import os, random, shutil, subprocess, tempfile
home = os.path.expanduser('~'); R = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/dist/git')
d = tempfile.mkdtemp(prefix='ct-', dir='/dev/shm'); hand = d + '/handoff'; open(hand, 'w').close()
base = {'PATH': os.environ['PATH'], 'HOME': d, 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_ORIGINAL': os.path.dirname(os.path.abspath(__file__)) + '/original.sh', 'HANDOFF': hand,
        'GIT_AUTHOR_NAME': 'A', 'GIT_AUTHOR_EMAIL': 'a@b', 'GIT_AUTHOR_DATE': '1700000000 +0100',
        'GIT_COMMITTER_NAME': 'C', 'GIT_COMMITTER_EMAIL': 'c@d', 'GIT_COMMITTER_DATE': '@1700000001 -0930'}
def git(*a, cwd, exe=R, env={}, inp=b''):
    e = {k: v for k, v in {**base, **env}.items() if v is not None}
    r = subprocess.run([exe, *a], cwd=cwd, env=e, input=inp, capture_output=True)
    return r.returncode, r.stdout, r.stderr
g = d + '/g'; os.mkdir(g); git('init', '-q', '-b', 'main', cwd=g); os.mkdir(g + '/sub')
for i in range(3):
    open(g + '/sub/f', 'w').write(str(i)); git('add', '-A', cwd=g); git('commit', '-qm', f'c{i}', cwd=g); git('tag', f't{i}', cwd=g)
git('tag', '-am', 'x', 'ann', cwd=g); open(g + '/msg', 'wb').write(b'from file, no newline'); git('gc', '-q', cwd=g)
o = d + '/o'; shutil.copytree(g, o)
rev = lambda n: git('rev-parse', n, cwd=g)[1].decode().strip()
T, C0, C1 = rev('HEAD^{tree}'), rev('t0'), rev('t1'); t = 'HEAD^{tree}'
cases = [([T, '-p', C0, '-m', 'one'], {}, b''), ([t, '-p', 'HEAD', '-m', 'one'], {}, b''), ([T, '-m', 'root'], {}, b''), ([T, '-p', C0, '-p', C1, '-m', 'a', '-m', 'b\n', '-m', 'c'], {}, b''),
    ([T, '-m', ''], {}, b'from stdin'), ([T, '-p', 'main'], {}, b'stdin no newline'), ([T], {}, b''), ([T], {}, b'\n\n  spaces  \n'), ([T, '-F', 'msg'], {}, b''), ([T, '-F', 'msg', '-m', 'x', '-F', 'msg'], {}, b''),
    ([T], {}, b'nul \0 here'), ([T], {}, b'latin \xe9\xff end'), ([T, '-m', b'arg \xe9 latin'], {}, b''), ([T, '-m', 'one', '-p', C0, '-p', C0], {}, b''), ([C0, '-m', 'x'], {}, b''), (['ann^{tree}', '-m', 'x'], {}, b''),
    ([T, '-p', T, '-m', 'x'], {}, b''), ([T, '-p', 'nothing', '-m', 'x'], {}, b''), (['1' * 40, '-m', 'x'], {}, b''), ([T, '-F', 'missing'], {}, b''), ([T, T, '-m', 'x'], {}, b''), ([], {}, b''), ([T[:9], '-p', C0[:7], '-m', 'short'], {}, b''),
    ([T, '-m', 'n'], {'GIT_AUTHOR_NAME': ' ., Z <x>\ny; ', 'GIT_COMMITTER_EMAIL': '<q@w>'}, b''), ([T, '-m', 'n'], {'GIT_AUTHOR_NAME': ''}, b''), ([T, '-m', 'n'], {'GIT_AUTHOR_NAME': '...'}, b''), ([T, '-m', 'n'], {'GIT_AUTHOR_NAME': 'J\xe9'.encode('latin-1')}, b''),
    ([T, '-m', 'n'], {'GIT_AUTHOR_DATE': '2020-01-02T03:04:05Z'}, b''), ([T, '-m', 'n'], {'GIT_AUTHOR_DATE': '1700000000'}, b''), ([T, '-m', 'n'], {'GIT_AUTHOR_DATE': 'junk'}, b''), ([T, '-m', 'n'], {'GIT_AUTHOR_DATE': '1700000000 +1545'}, b''), ([T, '-m', 'n'], {'GIT_AUTHOR_DATE': '1700000000 +0000'}, b''), ([T, '-m', 'n'], {'GIT_AUTHOR_DATE': '1700000000 -0000'}, b''),
    ([T, '-m', 'one'], {}, b'')]
random.seed(11); bits = [b'plain ', b'\n', b'\xc3\xa9', b'\xe2\x82\xac', b'\xf0\x9f\x98\x80', b'\xff', b'\xc0\x80', b'\xed\xa0\x80', b'\xef\xbf\xbe', b'\xef\xb7\x90', b'\xf4\x90\x80\x80', b'\xe2\x82', b'\xf0\x9f', b'\x80', b'\xf8\x88\x80\x80\x80', b'\xef\xbf\xbd']
for _ in range(400): cases.append(([T, '-p', C0], {}, b''.join(random.choice(bits) for _ in range(random.randint(1, 12)))))
bad = 0
def check(label, a, env, inp, cwd=''):
    global bad
    x, y = git('commit-tree', *a, cwd=g + cwd, env=env, inp=inp), git('commit-tree', *a, cwd=o + cwd, exe=O, env=env, inp=inp)
    same = x == y
    if same and x[0] == 0: same = git('cat-file', 'commit', x[1].strip(), cwd=g) == git('cat-file', 'commit', x[1].strip(), cwd=o)
    if not same: bad += 1; print('DIFF', label, a, env, inp, x, y)
for a, env, inp in cases: check('case', a, env, inp)
check('subfolder', ['HEAD^{tree}', '-p', 'HEAD', '-m', 'from below'], {}, b'', '/sub'); n = len(open(hand, 'rb').read().splitlines())
for r in (g, o): subprocess.run(['chmod', '-R', 'a-w', r + '/.git/objects'])
for m in ('no 1', 'no 2'): check('unwritable', [T, '-m', m], {}, b'')
check('unwritable, stdin', [T], {}, b'no 3')
for r in (g, o): subprocess.run(['chmod', '-R', 'u+w', r + '/.git/objects'])
x, y = [set(l for l in git('fsck', '--strict', cwd=r)[1].splitlines() if not l.startswith((b'dangling', b'notice'))) for r in (g, o)]
if x != y: bad += 1; print('FSCK', x ^ y)
# Without fixed dates only the seconds may differ.
for zone in ('UTC', 'America/St_Johns', 'Asia/Kolkata', '<-03>3'):
    e = {'GIT_AUTHOR_DATE': None, 'GIT_COMMITTER_DATE': None, 'TZ': zone}
    a, b = [git('cat-file', 'commit', git('commit-tree', T, '-m', 'now', cwd=r, exe=x, env=e)[1].strip(), cwd=r)[1].split() for r, x in ((g, R), (o, O))]
    if [w for w in a if not w.isdigit()] != [w for w in b if not w.isdigit()] or any(abs(int(p) - int(q)) > 5 for p, q in zip(a, b) if p.isdigit() and q.isdigit()): bad += 1; print('DIFF zone', zone, a, b)
print(f'same: {len(cases) + 8} commits, {bad} differences; {n} handed to the original'); subprocess.run(['rm', '-rf', d])
