"""Talking to another repository without HTTP: clone, ls-remote, fetch and push with folders of this machine and through `ssh`, ours against git's.
What is said, exit codes, both repositories and the order of hooks are compared. A stand-in for `ssh` runs the command here. Args: NEW [SECONDS] [SEED] [clone|ls|push...], or `lies` for a client
that sends damaged packs"""
import os, random, re, shutil, subprocess, sys, tempfile, time
O = os.path.abspath(sys.argv[1]); secs = float(sys.argv[2]) if len(sys.argv) > 2 else 60; seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1; only = sys.argv[4:]
G = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); G = G if os.path.exists(G) else '/usr/bin/git'
d = tempfile.mkdtemp(prefix='remote-', dir=os.environ.get('TMPDIR', '/tmp')); r = random.Random(seed); hand = d + '/hand'
# With the program that connects beside the new one, some addresses are HTTP, from git's own http-backend; one server asks for a login.
web = {}
if os.path.exists(os.path.dirname(O) + '/git-bit-https') or 'BLOOD_GIT_HTTPS' in os.environ:
    for how in ('', 'login'):
        w = subprocess.Popen([sys.executable, '-I', os.path.dirname(os.path.abspath(__file__)) + '/https_server.py', d, '--git', G, *(['--break', how] if how else [])], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True); web[w] = ('user:s%40x@' if how else '') + '127.0.0.1:' + w.stdout.readline().strip()
def script(name, text): open(name, 'w').write('#!/bin/sh\n' + text); os.chmod(name, 0o755)
os.mkdir(d + '/home'); script(d + '/orig', 'echo "$*" >> %s\nexec %s "$@"\n' % (hand, G))
for who, exe in (('r', G), ('o', O)):
    os.mkdir(f'{d}/bin{who}')
    for s in ('upload-pack', 'receive-pack'): os.symlink(exe, f'{d}/bin{who}/git-{s}')
    # Options, the host, and the command as one word.
    os.mkdir(f'{d}/ssh{who}'); script(f'{d}/ssh{who}/ssh', f'while [ $# -gt 1 ]; do shift; done\nPATH={d}/bin{who}:$PATH; export PATH; exec sh -c "$1"\n')
base = {'PATH': '/usr/bin:/bin', 'HOME': d + '/home', 'GIT_CONFIG_NOSYSTEM': '1', 'LC_ALL': 'C', 'GIT_TERMINAL_PROMPT': '0', **{k: v for k, v in os.environ.items() if k == 'BLOOD_GIT_HTTPS'}, 'GIT_TEMPLATE_DIR': os.path.dirname(os.path.dirname(G)) + '/share/git-core/templates', **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'), ('DATE', '1700000000 +0100'))}}
def run(who, *a, cwd, server=None, **more):
    env = {**base, 'BLOOD_GIT_ORIGINAL': d + '/orig', 'GIT_SSH_COMMAND': f'{d}/ssh{os.environ.get('SERVER', server or who)}/ssh', **more}
    if who == 'r': del env['BLOOD_GIT_ORIGINAL']
    try: return subprocess.run([G if who == 'r' else O, *a], cwd=cwd, env=env, capture_output=True, timeout=60, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired: return subprocess.CompletedProcess(a, 'waits for ever', b'', b'')
def git(*a, cwd): p = run('r', *a, cwd=cwd); assert p.returncode == 0, (a, p.stderr); return p.stdout.decode().strip()
def commit(w, n=1):
    for _ in range(n):
        for _ in range(r.randrange(1, 4)):
            p = w + '/' + r.choice(['a', 'b/c', 'x.sh', 'long/way', 'ü']) + str(r.randrange(5)); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').write(''.join('%d\n' % r.getrandbits(r.choice([3, 60])) for _ in range(r.randrange(1, 100))))
        git('add', '-A', cwd=w); git('commit', '-q', '--allow-empty', '-m', 'c%d' % r.randrange(999), cwd=w)
def make(w, n):
    os.mkdir(w); git('init', '-q', '-b', r.choice(['main', 'master', 'a/b']), cwd=w); git('config', 'uploadpack.allowFilter', 'true', cwd=w)
    for _ in range(n):
        commit(w)
        if r.random() < .3: git('branch', '-f', r.choice(['f/x', 'side', 'v1', 'b2']), cwd=w)
        if r.random() < .4: git('tag', '-f', *(['-am', 'note'] if r.random() < .5 else []), r.choice(['v1', 'v1.10', 'v1.9', 'v01.2', 'w']), cwd=w)
    if n and r.random() < .2: git('update-ref', 'refs/pull/1/head', 'HEAD', cwd=w)
    if n and r.random() < .15: git('checkout', '-q', '--detach', cwd=w)
    if n and r.random() < .1: git('checkout', '-q', '--orphan', 'gone', cwd=w)
    x = r.random()
    if n and x < .3: git('gc', '-q', cwd=w)
    elif n and x < .5: git('repack', '-q', '-d', cwd=w); commit(w) if r.random() < .5 and os.path.exists(w + '/.git/refs') else 0
def snap(w, top):
    out = {}
    if not os.path.isdir(w): return out
    for p, ds, fs in os.walk(w):
        for x in ds:
            if '/refs' not in p + x and '/logs' not in p + x: out[p[len(w):] + '/' + x + '/'] = 1
        for f in fs:
            q = p + '/' + f; n = q[len(w):]
            if '/objects/' in n: continue
            if n.endswith('/index') and '/.git/' in n: out[n] = run('r', 'ls-files', '-s', cwd=p[:p.index('/.git')]).stdout; continue
            out[n] = os.readlink(q) if os.path.islink(q) else (oct(os.stat(q).st_mode), open(q, 'rb').read().replace(top, b'TOP'))
    for x in list(out):
        if '/objects/' in x: del out[x]
    g = w if os.path.exists(w + '/HEAD') else w + '/.git'
    if os.path.isdir(g): out['objects'] = sorted(git('--git-dir', g, 'cat-file', '--batch-all-objects', '--batch-check', cwd=w).split('\n')); f = run('r', '--git-dir', g, 'fsck', '--full', '--no-dangling', cwd=w); out['fsck'] = f.returncode, f.stdout, f.stderr
    return out
def compare(what, prepare, calls, look):
    """`prepare` fills a folder, which is copied, then both sides make the same calls in it."""
    k = f'{d}/k'; shutil.rmtree(k, ignore_errors=True); os.makedirs(k + '/t'); prepare(k + '/t'); os.rename(k + '/t', k + '/r'); shutil.copytree(k + '/r', k + '/o', symlinks=True); got = []
    for who in 'ro':
        # Both work under the same name, as addresses are written down.
        os.rename(f'{k}/{who}', k + '/t'); said = []
        for cwd, a, more in calls: p = run(who, *a, cwd=k + '/t/' + cwd, **more); said.append((p.returncode, p.stdout, b'\n'.join(l for x in p.stderr.split(b'\n') for l in [re.sub(rb'^POST git-receive-pack .*', b'POST', x.split(b'\r')[-1])] if not l.startswith((b'hint:', b'remote: Enumerating', b'remote: Counting', b'remote: Compressing', b'remote: Total')))))
        got.append((said, {x: snap(k + '/t/' + x, k.encode()) for x in look})); os.rename(k + '/t', f'{k}/{who}')
    (a, x), (b, y) = got; why = [(calls[i][1], a[i], b[i]) for i in range(len(calls)) if a[i] != b[i]] + [(t, n, str(x[t].get(n))[:400], str(y[t].get(n))[:400]) for t in x for n in {**x[t], **y[t]} if x[t].get(n) != y[t].get(n)]
    return why
def address(name, top='../'):
    if web and ('HTTP' in os.environ or r.random() < .3): return f'http://{r.choice(list(web.values()))}/k/t/{name}'
    return r.choice([f'host:{d}/k/t/{name}'] if 'SSH' in os.environ else [top + name, top + name, top + name + '/', top + name + '/.git', f'file://{d}/k/t/{name}', f'host:{d}/k/t/{name}', f'me@host:{d}/k/t/{name}', f'ssh://me@host:22{d}/k/t/{name}', f'{d}/k/t/{name}'])
def some(k, l): return [x for o in r.sample(l, r.randrange(k + 1)) for x in o]
def t_clone():
    n = r.choice([0, 1, 3, 8]); s = r.getrandbits(32)
    def prepare(t): make(t + '/src', n); os.mkdir(t + '/full'); open(t + '/full/x', 'w').close(); os.mkdir(t + '/bare')
    o = some(3, [['-q'], ['--bare'], ['--mirror'], ['-o', 'up'], ['-b', 'side'], ['-b', 'v1'], ['-b', 'nope'], ['--no-tags'], ['-n'], ['-c', 'x.y=1'], ['--no-local'], ['--depth', '2'], ['--single-branch'], ['-l'], ['-c', 'core.autocrlf=input', '-c', 'x.y=2']])
    return prepare, [('', ['clone', *o, address('src', r.choice(['', './'])), *r.choice([[], ['w'], ['w'], ['full'], ['bare'], ['deep/er/w'], ['w/']])], {})], ['.']
def t_ls():
    n = r.choice([0, 1, 3, 8]); a = address('src')
    def prepare(t): make(t + '/src', n); make(t + '/w', 1); git('remote', 'add', r.choice(['origin', 'up']), a, cwd=t + '/w')
    o = some(3, [['--heads'], ['--tags'], ['--refs'], ['--symref'], ['-q'], ['--exit-code'], ['--sort=-v:refname'], ['--sort=version:refname'], ['--sort=refname'], ['--get-url'], ['-t'], ['--branches']])
    w = r.choice([[], ['origin'], [address('src')], [address('src')], [address('src'), 'HEAD'], [address('src'), 'v1*'], [address('src'), 'main', 'refs/heads/side'], ['../nope'], ['nope'], [address('src'), 'f/*'], [address('src'), 'zz']])
    return prepare, [(r.choice(['w', 'w', '.git/..'[:0]]), ['ls-remote', *o, *w] if w else ['ls-remote', *o], {})], []
def t_push():
    s = r.getrandbits(32); a = address('hub', '../'); far = r.random()
    def prepare(t):
        make(t + '/w', r.choice([1, 2, 4, 8])); w = t + '/w'
        if far < .15: git('init', '-q', '--bare', '-b', 'main', t + '/hub', cwd=t)
        else: git('clone', '-q', '--bare', w, t + '/hub', cwd=t)
        os.path.exists(t + '/hub/packed-refs') and git('--git-dir', t + '/hub', 'remote', 'remove', 'origin', cwd=t)
        git('config', 'http.receivepack', 'true', cwd=t + '/hub'); git('remote', 'add', 'origin', a, cwd=w)
        run('r', 'fetch', '-q', '../hub', '+refs/heads/*:refs/remotes/origin/*', cwd=w)
        if os.path.exists(w + '/.git/HEAD') and 'refs/heads' in open(w + '/.git/HEAD').read() and r.random() < .7: b = open(w + '/.git/HEAD').read().strip()[16:]; git('config', f'branch.{b}.remote', 'origin', cwd=w); git('config', f'branch.{b}.merge', 'refs/heads/' + r.choice([b, b, b, 'side']), cwd=w)
        for _ in range(r.randrange(4)):
            x = r.random(); tip = run('r', 'rev-parse', '-q', '--verify', 'HEAD~1', cwd=w).stdout.decode().strip()
            if x < .4: commit(w)
            elif x < .5 and tip: git('reset', '-q', '--hard', 'HEAD~1', cwd=w)
            elif x < .6: git('branch', '-f', r.choice(['new', 'side2', 'v1']), cwd=w) if run('r', 'rev-parse', '-q', '--verify', 'HEAD', cwd=w).returncode == 0 else 0
            elif x < .7: run('r', 'tag', '-f', *(['-am', 'n'] if r.random() < .5 else []), r.choice(['v1', 'v7', 'w']), cwd=w)
            elif x < .9:   # somebody else was faster
                o = t + '/o'; shutil.rmtree(o, ignore_errors=True)
                if run('r', 'clone', '-q', t + '/hub', o, cwd=t).returncode == 0 and run('r', 'rev-parse', 'HEAD', cwd=o).returncode == 0 and 'refs/heads' in open(o + '/.git/HEAD').read(): commit(o); run('r', 'push', '-q', 'origin', 'HEAD', cwd=o)
                shutil.rmtree(o, ignore_errors=True)
            else: git('update-ref', '-d', 'refs/remotes/origin/side', cwd=w)
        if os.path.exists(w + '/.git/index') and r.random() < .1: open(w + '/.git/hooks/pre-push', 'w').write('#!/bin/sh\necho "$@"; pwd; echo "$GIT_PREFIX-$GIT_DIR"; cat; exit %d\n' % r.choice([0, 0, 1])); os.chmod(w + '/.git/hooks/pre-push', 0o755)
    o = some(2, [['-f'], ['-u'], ['-q'], ['-v'], ['-n'], ['--porcelain'], ['--follow-tags'], ['--force-with-lease'], ['--no-verify'], ['--force-with-lease=side'], ['--force-with-lease=side:'], ['--atomic']])
    w = r.choice([[], [], ['origin'], ['origin', 'HEAD'], ['origin', 'HEAD'], ['origin', 'HEAD:fresh'], ['origin', '+HEAD~1:side'], ['origin', 'side', 'v1'], ['origin', 'side', 'v7', 'main'], ['origin', ':side'], ['-d', 'origin', 'side'], ['-d', 'origin', 'v1', 'nope'], ['--all'], ['--tags'], ['--mirror'], ['--all', 'origin', '--prune'], ['origin', 'refs/heads/*:refs/heads/w/*'], ['origin', ':'], ['origin', 'HEAD~1:refs/x/y'], ['origin', 'nope'], ['origin', 'v1:refs/tags/z'], [address('hub'), 'HEAD:refs/heads/new'], ['origin', 'HEAD^{tree}:refs/tags/tree'], ['origin', 'HEAD:refs/heads/side/way'], ['../nope'], ['nope'], ['origin', 'tag', 'v1'], ['origin', 'HEAD:nice'], ['origin', 'HEAD', 'side:side'], ['-d', 'origin', 'HEAD']])
    c = r.choice([[], [], [], [], ['-c', 'push.default=current'], ['-c', 'push.default=matching'], ['-c', 'push.default=upstream'], ['-c', 'push.autoSetupRemote=true'], ['-c', 'push.followTags=true'], ['-c', 'remote.pushDefault=origin']])
    return prepare, [('w', [*c, 'push', *o, *w], {})] + ([('w', ['status', '-sb'], {})] if r.random() < .3 else []), ['w', 'hub']
def t_remote():
    """The settings, refs and reflogs that `git remote` changes, and fetches from several remotes."""
    a = address('hub'); b = address('hub2')
    def prepare(t):
        make(t + '/w', r.choice([2, 4, 8])); w = t + '/w'; git('clone', '-q', '--bare', w, t + '/hub', cwd=t); git('clone', '-q', '--bare', w, t + '/hub2', cwd=t)
        for h in ('/hub', '/hub2'): run('r', '--git-dir', t + h, 'remote', 'remove', 'origin', cwd=t)
        run('r', '--git-dir', t + '/hub2', 'update-ref', 'refs/heads/only2', 'HEAD', cwd=t); git('remote', 'add', 'origin', a, cwd=w); git('remote', 'add', 'up', b, cwd=w)
        if r.random() < .8: run('r', 'fetch', '-q', '--all', cwd=w)
        if r.random() < .5: run('r', 'remote', 'set-head', 'origin', '-a', cwd=w)
        if r.random() < .3: run('r', 'pack-refs', '--all', cwd=w)
        if r.random() < .3: git('symbolic-ref', 'refs/remotes/up/HEAD', 'refs/remotes/up/' + r.choice(['main', 'gone']), cwd=w)
        head = open(w + '/.git/HEAD').read().strip()
        if 'refs/heads/' in head: git('config', f'branch.{head[16:]}.remote', r.choice(['origin', 'up']), cwd=w); git('config', f'branch.{head[16:]}.merge', 'refs/heads/main', cwd=w)
        if r.random() < .5: run('r', '--git-dir', t + '/hub', 'update-ref', '-d', r.choice(['refs/heads/side', 'refs/heads/f/x', 'refs/heads/new']), cwd=t)
        if r.random() < .3: git('config', *r.choice([('remote.up.skipFetchAll', 'true'), ('remote.pushDefault', 'up'), ('fetch.prune', 'true'), ('remotes.all', 'up origin'), ('remote.origin.tagOpt', '--no-tags'), ('fetch.all', 'true')]), cwd=w)
    n = lambda: r.choice(['origin', 'origin', 'up', 'up', 'third', 'nope']); calls = []
    for _ in range(r.randrange(1, 5)): calls.append(('w', r.choice([
        ['remote', 'add', *some(2, [['-f'], ['-t', 'main'], ['-t', 'side'], ['-m', 'main'], ['--no-tags'], ['--tags'], ['--mirror=fetch'], ['--mirror=push']]), n(), r.choice([a, b])], ['remote', r.choice(['remove', 'rm']), n()], ['remote', 'rename', n(), n()],
        ['remote', 'set-url', *some(1, [['--push'], ['--add'], ['--delete']]), n(), r.choice([a, b, 'x'])], ['remote', 'set-url', n(), 'y', r.choice(['hub', 'zz'])], ['remote', 'set-head', n(), r.choice(['-a', '-d', 'main', 'side', 'nope'])],
        ['remote', 'set-branches', *some(1, [['--add']]), n(), r.choice(['main', '*', 'side'])], ['remote', 'show', *some(1, [['-n']]), n()], ['remote', 'prune', *some(1, [['-n']]), n()], ['remote', 'update', *some(1, [['-p']]), *r.choice([[], [], ['up'], ['origin', 'up'], ['all']])],
        ['remote', '-v'], ['remote', 'get-url', n()], ['fetch', '--all', *some(1, [['--prune'], ['-q'], ['--tags'], ['--force']])], ['fetch', '--multiple', 'origin', n()], ['fetch', 'all'], ['fetch']]), {}))
    return prepare, calls, ['w']
def lies():
    """A client that sends a damaged pack, or one without all it should have: nothing may move that isn't whole."""
    t = f'{d}/k'; shutil.rmtree(t, ignore_errors=True); os.mkdir(t); make(t + '/w', 3); w = t + '/w'
    if run('r', 'rev-parse', 'HEAD', cwd=w).returncode: return []
    git('clone', '-q', '--bare', w, t + '/hub', cwd=t); git('checkout', '-q', '--detach', cwd=w); commit(w, r.randrange(1, 4)); new = git('rev-parse', 'HEAD', cwd=w)
    ids = [l.split()[0] for l in git('rev-list', '--objects', new, '--not', '--branches', '--tags', cwd=w).split('\n') if l]; how = r.choice(['whole', 'lack', 'lack', 'flip', 'cut', 'none', 'name'])
    if how == 'lack': ids.remove(r.choice(ids))
    if how == 'none': ids = []
    pack = bytearray(subprocess.run([G, 'pack-objects', '--stdout', '-q'], cwd=w, env=base, input='\n'.join(ids + ['']).encode() if ids else b'', capture_output=True).stdout)
    if how == 'flip': pack[r.randrange(len(pack))] ^= 1 << r.randrange(8)
    if how == 'cut': pack = pack[:r.randrange(len(pack))]
    line = f"{'0' * 40} {new if how != 'name' else '1' * 40} refs/heads/fresh\0report-status".encode(); before = git('--git-dir', t + '/hub', 'show-ref', cwd=t); size = r.choice([None, 0])
    if size == 0: git('--git-dir', t + '/hub', 'config', 'receive.unpackLimit', '1', cwd=t)
    p = subprocess.run([O, 'receive-pack', t + '/hub'], env={**base, 'BLOOD_GIT_ORIGINAL': d + '/orig'}, input=b'%04x' % (len(line) + 4) + line + b'0000' + bytes(pack), capture_output=True, timeout=60)
    after = git('--git-dir', t + '/hub', 'show-ref', cwd=t); f = run('r', '--git-dir', t + '/hub', 'fsck', '--full', '--no-dangling', cwd=t); left = [x for _, _, fs in os.walk(t + '/hub') for x in fs if 'tmp_' in x or x.endswith('.lock')]; moved = after != before
    return [(how, 'moved', moved, 'fsck', f.returncode, f.stderr[-200:], left, p.stdout[-200:], p.stderr[-300:])] if moved != (how == 'whole') or f.returncode or left else []
kinds = {k[2:]: v for k, v in list(globals().items()) if k.startswith('t_') and (not only or k[2:] in only)}
n = {k: 0 for k in kinds}; bad = 0; end = time.time() + secs; passed = {}
if 'lies' in only:
    wrong = []; count = 0
    while time.time() < end: wrong += lies(); count += 1
    print(*wrong[:5], sep='\n'); print(f'lies: {count} packs, {len(wrong)} wrong'); shutil.rmtree(d); [w.kill() for w in web]; sys.exit(bool(wrong))
for s in iter(lambda: 0 if time.time() > end else r.getrandbits(40), 0):
    s = int(os.environ.get('ONE', s)); end = 0 if 'ONE' in os.environ else end; r.seed(s); k = r.choice(list(kinds)); open(hand, 'w').close(); prepare, calls, look = kinds[k](); why = compare(k, prepare, calls, look); n[k] += 1
    for l in open(hand): l = l.strip().replace(d, 'D'); passed[l] = passed.get(l, 0) + 1
    if why:
        bad += 1
        if bad <= int(os.environ.get('SHOW', 5)): print('DIFF', s, [c[1] for c in calls], *[str(w)[:900] for w in why[:4]], sep='\n   ', flush=True)
    r.seed(s + 1)
print(f'same: {n}, {bad} differences; {sum(passed.values())} left to the original', *sorted(passed.items(), key=lambda x: -x[1])[:12], sep='\n  '); [w.kill() for w in web]; 'KEEP' in os.environ or shutil.rmtree(d)
