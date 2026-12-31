"""clone: ours against git's, over HTTP from git's own http-backend. Everything in the new folder is compared, then `fetch` and `status` by git. Args: [NEW]"""
import concurrent.futures as cf, itertools, os, random, shutil, subprocess, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__)); G = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); G = G if os.path.exists(G) else '/usr/bin/git'; O = os.path.abspath(sys.argv[1]); r = random.Random(4)
d = tempfile.mkdtemp(prefix='clone-', dir='/dev/shm'); os.mkdir(d + '/home'); os.mkdir(d + '/srv'); open(d + '/orig', 'w').write('#!/bin/sh\necho "$1" >> "$HANDOFF"\nexec %s "$@"\n' % G); os.chmod(d + '/orig', 0o755)
env = {'PATH': '/usr/bin:/bin', 'HOME': d + '/home', 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_ORIGINAL': d + '/orig', 'GIT_TERMINAL_PROMPT': '0', 'GIT_NO_LAZY_FETCH': '1', 'GIT_TEMPLATE_DIR': os.path.dirname(os.path.dirname(G)) + '/share/git-core/templates', **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'), ('DATE', '1700000000 +0100'))}}
def run(exe, *a, cwd=d, **more):
    try: return subprocess.run([exe, *a], cwd=cwd, env={**env, **more}, capture_output=True, text=True, errors='replace', timeout=20)
    except subprocess.TimeoutExpired: return subprocess.CompletedProcess(a, 'waits for ever', '', '')
def git(*a, cwd): p = run(G, *a, cwd=cwd); assert p.returncode == 0, (a, p.stderr); return p.stdout.strip()
def make(name, n):
    w = d + '/srv/' + name; os.mkdir(w); git('init', '-q', '-b', 'main', cwd=w); git('config', 'uploadpack.allowFilter', 'true', cwd=w); git('config', 'uploadpack.allowAnySHA1InWant', 'true', cwd=w)
    for i in range(n):
        for _ in range(r.randrange(1, 5)):
            p = w + '/' + r.choice(['a', 'b/c', 'b/d e', 'x.sh', 'long/way/down', 'ü']) + str(r.randrange(5)); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').write(''.join('%d\n' % r.getrandbits(r.choice([3, 60])) for _ in range(r.randrange(1, 200)))); os.chmod(p, r.choice([0o644, 0o755]))
        if i == 3: os.symlink('a0', w + '/link')
        git('add', '-A', cwd=w); git('commit', '-qm', 'c%d' % i, cwd=w)
        if r.random() < .3: git('branch', r.choice(['f/', '']) + 'b%d' % i, cwd=w)
        if r.random() < .3: git('tag', *(['-am', 'note'] if r.random() < .5 else []), 'v%d' % i, cwd=w)
    if name == 'odd': git('tag', '-am', 'tag of a tag', 'vv', git('rev-parse', git('tag', cwd=w).split()[-1], cwd=w), cwd=w); git('update-ref', 'refs/pull/1/head', 'HEAD~2', cwd=w); git('branch', "we!rd", cwd=w)
    if name == 'attr': open(w + '/.gitattributes', 'w').write('*.up filter=up\n'); open(w + '/z.up', 'w').write('x\n'); git('add', '-A', cwd=w); git('commit', '-qm', 'attr', cwd=w)
    if name == 'detached': git('checkout', '-q', '--detach', cwd=w)
    if name == 'module': git('update-index', '--add', '--cacheinfo', '160000,' + git('rev-parse', 'HEAD', cwd=w) + ',sub', cwd=w); git('commit', '-qm', 'sub', cwd=w)
    if name == 'modes':
        blob = git('rev-parse', 'HEAD:' + git('ls-tree', '--name-only', '-r', 'HEAD', cwd=w).split('\n')[0].strip('"'), cwd=w); raw = lambda *e: subprocess.run([G, 'hash-object', '-t', 'tree', '-w', '--stdin', '--literally'], cwd=w, env=env, input=b''.join(m.encode() + b' ' + n.encode() + b'\0' + bytes.fromhex(i) for m, n, i in e), capture_output=True).stdout.decode().strip()
        nul = subprocess.run([G, 'hash-object', '-w', '--stdin'], cwd=w, env=env, input=b'a0\0rest', capture_output=True).stdout.decode().strip(); t = raw(('104755', 'a', blob), ('100664', 'b', blob), ('120000', 'cut', nul), ('0', 'none', '1' * 40)); git('update-ref', 'refs/heads/main', git('commit-tree', t, '-p', 'main', '-m', 'odd modes', cwd=w), cwd=w); return
    if r.random() < .5: git('gc', '-q', cwd=w)
    if name.startswith('name'):   # names git doesn't allow, or that aren't UTF-8
        git('pack-refs', '--all', cwd=w); q = w + '/.git/packed-refs'; head, *rest = [l for l in open(q, 'rb').read().split(b'\n') if l and l[:1] != b'^']; i = git('rev-parse', 'main', cwd=w).encode()
        rest += [i + b' ' + x for x in ([b'refs/heads/x.lock', b'refs/tags/t.lock'] if name == 'name-lock' else [b'refs/heads/\xff', b'refs/tags/caf\xe9'])]; open(q, 'wb').write(b'\n'.join([b'# pack-refs with: sorted ', *sorted(rest, key=lambda l: l[41:]), b'']))
for name, n in (('one', 1), ('few', 6), ('many', 40), ('odd', 12), ('attr', 4), ('module', 5), ('detached', 5), ('modes', 2), ('name-lock', 4), ('name-byte', 4)): make(name, n)
os.mkdir(d + '/srv/empty'); git('init', '-q', cwd=d + '/srv/empty')
serve = []; port = {}
for how in ('', 'move', 'login', 'html', 'cut', 'flip', 'slow', 'noend', 'extra'):
    p = subprocess.Popen([sys.executable, '-I', here + '/https_server.py', d + '/srv', '--git', G, *(['--break', how] if how else [])], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True); serve.append(p); port[how] = p.stdout.readline().strip()
def snap(w, base):
    out = {}; say = lambda t: t.replace(base, 'BASE')
    for p, ds, fs in os.walk(w):
        for f in fs + [x for x in ds if os.path.islink(p + '/' + x)]:
            q = p + '/' + f; n = q[len(w):]
            if n.endswith('.promisor'): out['promisor ' + str(os.path.getsize(q))] = open(q, errors='backslashreplace').read(); continue
            if '/objects/pack/' in n: continue
            if n == '/.git/index': out[n] = git('ls-files', '-s', '--debug', cwd=w).count('\n') and git('ls-files', '-s', cwd=w); continue
            out[n] = 'link ' + os.readlink(q) if os.path.islink(q) else (oct(os.stat(q).st_mode), say(open(q, errors='backslashreplace').read()))
        for x in ds: out[p[len(w):] + '/' + x + '/'] = oct(os.stat(p + '/' + x).st_mode)
    if os.path.isdir(w + '/.git'):
        out['objects'] = sorted(git('cat-file', '--batch-all-objects', '--batch-check', cwd=w).split('\n')); out['packs'] = sorted(oct(os.stat(w + '/.git/objects/pack/' + f).st_mode) + f.rsplit('.')[-1] for f in os.listdir(w + '/.git/objects/pack')); out['status'] = run(G, 'status', '--porcelain', '-b', cwd=w).stdout
        f = run(G, 'fsck', '--full', cwd=w); out['fsck'] = f.returncode, f.stdout
    return out
OPTS = [[], ['-q'], ['--depth', '1'], ['--depth=3', '-q'], ['--depth', '2', '--no-single-branch'], ['--single-branch'], ['--no-tags'], ['-n'], ['--depth', '1', '--no-tags', '-q'], ['--single-branch', '--no-tags'], ['--depth', '100'], ['--filter=blob:none'], ['--filter=blob:none', '-n'], ['--filter=blob:none', '--depth', '1'], ['--filter=blob:none', '--no-tags', '-q'], ['--filter=blob:none', '--single-branch']]
todo = [(n, o, '') for n in ('name-lock', 'name-byte') for o in ([], ['--depth', '1'], ['--single-branch'], ['--filter=blob:none'])] + [(name, o, how) for name in ('one', 'few', 'many', 'odd', 'attr', 'module', 'detached', 'empty') for o in OPTS for how in [r.choice(['', '', 'slow'])]] + [('many', o, how) for how in ('move', 'login', 'html', 'cut', 'flip') for o in ([], ['--depth', '2'])] + [('many', ['-b', b, *o], '') for b in git('branch', '--format=%(refname:short)', cwd=d + '/srv/many').split()[:4] + ['nope', 'v3'] for o in ([], ['--depth', '1'])] + [('many', ['--depth', '1', '--no-single-branch', *o], '') for o in ([], ['-q'])] + [('modes', o, '') for o in ([], ['--depth', '1'], ['-n'])] + [('detached', ['-b', 'main', *o], '') for o in ([], ['--depth', '1'], ['-q'])] + [('many', o, how) for how in ('noend', 'extra') for o in ([], ['--depth', '2'])] + [('few', ['+slash'], ''), ('nosuch', [], ''), ('few/', [], ''), ('few/.git', [], '')]
# How far it is only shows where writing the files takes more than two seconds.
timeless = lambda said: ''.join(l for l in said.replace('\r', '\n').splitlines(True) if not l.startswith('Updating files:'))
def case(x):
    k, (name, o, how) = x; got = []
    for n, exe in (('r', G), ('o', O)):
        b = f'{d}/{k}{n}'; os.mkdir(b); url = f'http://127.0.0.1:{port[how]}/{name}'; more = [['w'], [], ['w'], []][k % 4]
        if k % 5 == 0 and more: os.mkdir(b + '/w')
        if '+slash' in o: more = ['w//']
        p = run(exe, 'clone', *[x for x in o if x != '+slash'], url, *more, cwd=b, HANDOFF=b + '.hand', GIT_NO_LAZY_FETCH='0'); got.append((p.returncode, p.stderr.replace(b, 'BASE'), {t: snap(b + '/' + t, b) for t in os.listdir(b)}))
    hand = os.path.exists(f'{d}/{k}o.hand') and open(f'{d}/{k}o.hand').read().split(); hand = bool(hand and hand[0] == 'clone'); a, b = got; why = []
    if a[0] != b[0]: why.append(('status', a[0], b[0], b[1][-300:]))
    if how not in ('cut', 'flip') and timeless(a[1]) != timeless(b[1]): why.append(('says', a[1][-200:], b[1][-200:]))
    if a[2] != b[2]: why.append(('files', [(t, q, str(a[2].get(t, {}).get(q))[:300], str(b[2].get(t, {}).get(q))[:300]) for t in {**a[2], **b[2]} for q in {**a[2].get(t, {}), **b[2].get(t, {})} if a[2].get(t, {}).get(q) != b[2].get(t, {}).get(q)][:5]))
    return (name, o, how, why) if why else None, hand
# Objects that stay with another repository: the source itself, or one that has all of it, an older part, more, something else, or isn't there.
def lender(name, how):
    p = f'{d}/lend-{name}-{how}'; git('clone', '-q', '--bare', f'{d}/srv/{name}', p, cwd=d)
    if how == 'part': git('for-each-ref', '--format=delete %(refname)', cwd=p); keep = git('rev-parse', 'main~3', cwd=p); [git('update-ref', '-d', x, cwd=p) for x in git('for-each-ref', '--format=%(refname)', cwd=p).split() if x != 'refs/heads/main']; git('update-ref', 'refs/heads/main', keep, cwd=p); git('reflog', 'expire', '--expire=now', '--all', cwd=p); git('gc', '-q', '--prune=now', cwd=p)
    if how == 'more': git('update-ref', 'refs/heads/extra', git('commit-tree', 'main^{tree}', '-p', 'main', '-m', 'more', cwd=p), cwd=p)
    return p
LEND = {(n, h): lender(n, h) for n in ('few', 'many', 'odd') for h in ('all', 'part', 'more')}; LEND.update({(n, 'else'): f'{d}/srv/one' for n in ('few', 'many', 'odd')}); LEND.update({(n, 'none'): 'nowhere' for n in ('few', 'many', 'odd')})
git('clone', '-q', '--shared', f'{d}/srv/many', f'{d}/srv/borrower', cwd=d); open(f'{d}/srv/borrower/own', 'w').write('own\n'); git('add', 'own', cwd=f'{d}/srv/borrower'); git('commit', '-qm', 'own', cwd=f'{d}/srv/borrower')
close = [(n, w, ['--shared', *o]) for n in ('few', 'many', 'odd', 'borrower', 'empty', 'detached') for w in ('path', 'file') for o in ([], ['--bare'], ['-n', '--single-branch'], ['--dissociate'])] + [('borrower', w, o) for w in ('path', 'file', 'http') for o in ([], ['--bare'])]
close += [(n, w, [r.choice(['--reference', '--reference', '--reference-if-able']), LEND[n, h], *o]) for n in ('few', 'many', 'odd') for h in ('all', 'part', 'more', 'else', 'none') for w in ('path', 'file', 'http') for o in ([], r.choice([['--single-branch'], ['--bare'], ['--dissociate'], ['-n', '-q'], ['--no-tags'], ['--mirror'], ['--shared']]))]
def near(x):
    k, (name, way, o) = x; got = []
    for n, exe in (('r', G), ('o', O)):
        b = f'{d}/n{k}{n}'; os.mkdir(b); url = {'path': f'{d}/srv/{name}', 'file': f'file://{d}/srv/{name}', 'http': f'http://127.0.0.1:{port[""]}/{name}'}[way]
        p = run(exe, 'clone', *o, url, 'w', cwd=b, HANDOFF=b + '.hand'); w = b + '/w'; s = snap(w, b) if os.path.exists(w) else {}; f = w + ('/.git' if os.path.isdir(w + '/.git') else '') + '/objects/info/alternates'; s['lent'] = open(f).read() if os.path.exists(f) else None
        # What is stored again is up to both sides, as long as nothing is missing.
        s = {k: v for k, v in s.items() if '/.git/objects/' not in k and '/w/objects/' not in k and not k.startswith('/objects/') and not k.endswith('info/refs')}; s.pop('packs', 0); s['whole'] = os.path.isdir(w) and run(G, 'rev-list', '--all', '--objects', cwd=w).stdout.count('\n'); got.append((p.returncode, timeless(p.stderr.replace(b, 'BASE')), s))
    hand = os.path.exists(f'{d}/n{k}o.hand') and open(f'{d}/n{k}o.hand').read().split(); a, b = got; why = [z for z in (('status', a[0], b[0]) if a[0] != b[0] else None, ('says', a[1][-300:], b[1][-300:]) if a[1] != b[1] else None) if z] + [(p, str(a[2].get(p))[:300], str(b[2].get(p))[:300]) for p in sorted({*a[2], *b[2]}) if a[2].get(p) != b[2].get(p)]
    # git gives up here when a lender has all of it: it looks for the commit where it had been.
    if '--dissociate' in o and a[0] == 128 and b[0] == 0 and 'unable to parse commit' in a[1]: why = []
    return (name, way, o, why[:4]) if why else None, bool(hand and hand[0] == 'clone')
with cf.ThreadPoolExecutor(8) as pool: res = list(pool.map(case, enumerate(todo))) + list(pool.map(near, enumerate(close))); todo += close
[p.kill() for p in serve]; bad = [b for b, _ in res if b]
for b in bad[:int(os.environ.get('SHOW', 6))]: print('DIFF', str(b)[:1500])
print(f'same: {len(todo)} clones, {len(bad)} differences; {sum(h for _, h in res)} left to the original'); shutil.rmtree(d)
