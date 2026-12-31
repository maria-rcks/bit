"""apply: ours against real git, with random patches: right, shifted, reversed, damaged, from a file or a pipe.
Files with their modes, the index, objects, words and exit status have to be the same."""
import concurrent.futures as cf, os, random, shutil, subprocess, sys, tempfile
home = os.path.expanduser('~'); R = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/dist/git'); d = tempfile.mkdtemp(prefix='ap-', dir='/dev/shm')
base = {'PATH': os.environ['PATH'], 'HOME': d, 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_ORIGINAL': os.path.dirname(os.path.abspath(__file__)) + '/original.sh', **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'), ('DATE', '1700000000 +0000'))}}
def run(exe, *a, cwd, inp=b'', hand='/dev/null'): r = subprocess.run([exe, *a], cwd=cwd, env={**base, 'HANDOFF': hand}, input=inp, capture_output=True); return r.returncode, r.stdout, r.stderr
def shape(g):
    out = {}
    for p, ds, fs in os.walk(g):
        if p == g: ds.remove('.git')
        for x in ds + fs: q = f'{p}/{x}'; s = os.lstat(q); out[q[len(g):]] = (oct(s.st_mode), os.readlink(q) if os.path.islink(q) else open(q, 'rb').read() if os.path.isfile(q) else '')
    out['index'] = run(R, 'ls-files', '-s', '-v', cwd=g)[1]; out['status'] = run(R, 'status', '--porcelain', cwd=g)[1]; out['fsck'] = run(R, 'fsck', cwd=g)[0]; out['locks'] = [f for f in os.listdir(g + '/.git') if 'lock' in f]
    return out
NAMES = ['a', 'b c', 'd/e', 'd/f', 'd/g/h', 'é', 'run', 'x.bat', 'new', 'd/new', 'z/y/x']
def text(r, n): return [b'\0\1' * r.randint(1, 90) + b'\n'] + [b'z%d\0' % k for k in range(n * 3)] if r.random() < .06 else [r.choice([b'one', b'two', b'three', b'', b'}', b'    x', b'\ty', b'line %d' % r.randint(0, 40)]) + b'\n' for _ in range(n)]
def edit(r, g, k):
    for _ in range(k):
        p = f'{g}/{r.choice(NAMES)}'; x = r.random()
        try:
            if not os.path.exists(p): os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(b''.join(text(r, r.choice([0, 1, 5, 40]))))
            elif x < .7:
                l = open(p, 'rb').read().splitlines(True)
                for _ in range(r.randint(1, 4)): i = r.randint(0, len(l)); l[i:i + r.randint(0, 3)] = text(r, r.randint(0, 3))
                b = b''.join(l); b = b[:-1] if r.random() < .1 else b + b'end' if r.random() < .05 else b.replace(b'\n', b'\r\n') if r.random() < .04 else b + b'\0' if r.random() < .03 else b + b'space \n' if r.random() < .05 else b; open(p, 'wb').write(b)
            elif x < .8: os.unlink(p)
            elif x < .9: os.chmod(p, os.stat(p).st_mode ^ 0o111)
            else: q = f'{g}/{r.choice(NAMES)}'; os.path.exists(q) or (os.makedirs(os.path.dirname(q), exist_ok=True), os.rename(p, q))
        except OSError: pass
def gaps(r, g):
    # White space that somebody else has changed.
    for n in NAMES:
        p = f'{g}/{n}'
        if os.path.isfile(p) and r.random() < .7:
            l = open(p, 'rb').read().split(b'\n')
            for i in range(len(l)):
                x = r.random()
                if x < .04: l[i] += r.choice([b' ', b'\t', b'  ', b'\r'])
                elif x < .1: l[i] = l[i].replace(b' ', r.choice([b'  ', b'\t', b' \t', b'']), 1)
                elif x < .13: l[i] = r.choice([b' ', b'  \t', b'\t']) + l[i]
            open(p, 'wb').write(b'\n'.join(l) + b'\n' * r.choice([0, 0, 0, 1, 2]))
def damage(r, p):
    l = p.splitlines(True); i = r.randrange(len(l)) if l else 0; x = r.random()
    if not l: return p
    if x < .3: del l[i]
    elif x < .5: l.insert(i, r.choice([b'junk\n', b'+more\n', b' \n', b'\n', b'@@ -1,2 +1,2 @@\n']))
    elif x < .6: l = l[:i]
    elif x < .7: l = [y.replace(b'100644', b'100755') for y in l]
    elif x < .8: l = [b'From: someone\n\nwords\n---\n'] + l + [b'-- \n2.47.3\n\n']
    elif x < .9: l[i] = l[i].replace(b'a/', b'../').replace(b'1', b'2')
    else: l = l + l
    return b''.join(l)
def case(seed):
    r = random.Random(seed); w = f'{d}/{seed}'; m = w + '/m'; os.makedirs(m); git = lambda *a: run(R, *a, cwd=m); git('init', '-q', '-b', 'main'); bad = []; n = [0, 0, 0, []]
    if r.random() < .3: open(m + '/.gitattributes', 'w').write(r.choice(['* text=auto eol=lf\n*.bat text eol=crlf\n', '* text=auto\n', 'a filter=no\n', 'a -text\n']))
    edit(r, m, 9); git('add', '-A'); git('commit', '-qm', 'one')
    if r.random() < .1: git('config', *r.choice([('apply.whitespace', r.choice(['fix', 'fix', 'nowarn', 'error', 'bad'])), ('apply.ignorewhitespace', r.choice(['change', 'change', 'no', 'bad'])), ('core.whitespace', 'tab-in-indent'), ('core.fileMode', 'false'), ('core.autocrlf', 'input')]))
    edit(r, m, r.randint(1, 5)); git('add', '-A'); patch = run(r.choice([R, O]), 'diff', '--cached', *r.choice([[], [], ['-M'], ['-U1'], ['-U0'], ['--no-prefix'], ['--binary'], ['-R'], ['--no-renames'], ['-U9'], ['--binary', '-M'], ['--full-index']]), cwd=m)[1]; git('commit', '-qm', 'two', '--allow-empty')
    for step in range(6):
        back = r.random() < .5; git('checkout', '-qf', 'main' if back else 'main~1'); git('clean', '-fdq'); p = damage(r, patch) if r.random() < .3 else patch
        if r.random() < .35: edit(r, m, 1); r.random() < .5 and git('add', '-A')
        loose = r.random() < .25; loose and (gaps(r, m), r.random() < .8 and git('add', '-A'))
        a = [o for o, k in (('--check', .15), (r.choice(['--ignore-whitespace', '--ignore-space-change', '--whitespace=fix', '--whitespace=fix']), .8 * loose), ('-R', .85 if back else .1), ('--whitespace=' + r.choice(['nowarn', 'warn', 'fix', 'error', 'error-all']), .25)) if r.random() < k] + r.choice([[], [], ['--index'], ['--cached']]) + r.choice([[]] * 12 + [['-v'], ['-q'], ['--stat'], ['--numstat', '-z'], ['--summary', '--numstat', '--apply'], ['--include=d/*'], ['--exclude=*e*'], ['--directory=d'], ['--directory=up/', '-p1'], ['-p0'], ['-p2'], ['--unidiff-zero']])
        if '--check' not in a and '--cached' not in a and r.random() < .15: a.append(r.choice(['--reject', '--reject', '-3']) if '--index' not in a else '--reject')
        sub = r.choice(['', '', '', '', 'd'])
        if sub and not os.path.isdir(m + '/' + sub): sub = ''
        piped = r.random() < .4
        if not piped: open(w + '/p', 'wb').write(p); a += ['../p' if not sub else '../../p'] * r.choice([1] * 12 + [2])
        elif r.random() < .5: a.append('-')
        git('update-index', '-q', '--refresh'); got = []
        for exe, k in ((R, 'r'), (O, 'o')):
            t = f'{w}/{k}'; shutil.rmtree(t, ignore_errors=True); shutil.copytree(m, t, symlinks=True)
            if '--index' in a or '-3' in a: run(R, 'update-index', '-q', '--refresh', cwd=t); os.utime(t + '/.git/index', (2e9, 2e9))
            open(w + '/hand', 'w').close(); got.append((run(exe, 'apply', *a, cwd=t + '/' + sub, inp=p if piped else b'', hand=w + '/hand'), shape(t)))
        n[0] += 1; n[1] += got[0][0][0] == 0; theirs = got[0][0][0] == 0 and os.path.getsize(w + '/hand') > 0; n[2] += theirs; theirs and n[3].append((seed, step, a, p[:1500]))
        # With the index bit changes nothing when one of several patches doesn't fit; git leaves the files of the earlier ones changed and the index as it was.
        torn = sum(x.endswith('../p') for x in a) > 1 and got[0][0][0] and {'--index', '--cached', '-3'} & {*a}
        if got[0][0][0] != got[1][0][0] if torn else got[0] != got[1]: x, y = got[0][1], got[1][1]; bad.append(f'DIFF seed {seed} step {step} apply {a}: said {got[0][0]} / {got[1][0]} | ' + str([(k, x.get(k), y.get(k)) for k in {**x, **y} if x.get(k) != y.get(k)][:3])[:700])
    shutil.rmtree(w); return n, bad
with cf.ProcessPoolExecutor(16) as pool: got = list(pool.map(case, range(int(os.environ.get("FROM", 0)), int(sys.argv[1]) if sys.argv[1:] else 400)))
bad = [b for _, x in got for b in x]; t = [sum(n[k] for n, _ in got) for k in range(3)]
if os.environ.get('WHY'): print(*[x for n, _ in got for x in n[3]][:int(os.environ['WHY'])], sep='\n')
print('\n'.join(bad[:int(os.environ.get('SHOW', 7))])); print(f'same: {t[0]} patches applied, {len(bad)} differences; of {t[1]} that git takes, {t[2]} went to the original'); subprocess.run(['rm', '-r', d])
