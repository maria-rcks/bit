"""Partial clones: objects that aren't here have to be fetched, never called missing.
Each command runs in a clone without most file contents, by git and by ours; results have to be equal."""
import concurrent.futures as cf, os, re, shutil, signal, subprocess, tempfile, time
home = os.path.expanduser('~'); R = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/dist/git'); d = tempfile.mkdtemp(prefix='partial-', dir=os.environ.get('TMP_RUN', '/dev/shm')); hand = d + '/handoff'; open(hand, 'w').close()
env = {'PATH': os.environ['PATH'], 'HOME': d, 'GIT_CONFIG_NOSYSTEM': '1', **({'GIT_EXEC_PATH': '/opt/git-2.47.3/libexec/git-core'} if R.startswith('/opt/') else {}), 'BLOOD_GIT_ORIGINAL': os.path.dirname(os.path.abspath(__file__)) + '/original.sh', 'HANDOFF': hand, **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'), ('DATE', '1700000000 +0000'))}}
def git(*a, cwd=d, exe=R, inp='', more={}): r = subprocess.run([exe, *a], cwd=cwd, env={**env, **more}, input=inp, capture_output=True, text=True); return r.returncode, r.stdout, r.stderr
def put(p, t): os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').write(t)
s = d + '/source'; git('init', '-q', '-b', 'main', s); git('config', 'uploadpack.allowFilter', 'true', cwd=s); git('config', 'uploadpack.allowAnySHA1InWant', 'true', cwd=s)
for c in range(3):
    for i in range(6): put(f'{s}/k{i % 2}/f{i}', f'{c} {i}\n' if i >= c * 2 else f'old {i}\n')
    put(s + '/top', str(c)); git('add', '-A', cwd=s); git('commit', '-qm', f'c{c}', cwd=s); git('tag', f'v{c}', cwd=s)
git('branch', 'side', 'v0', cwd=s)
ALT = {'GIT_INDEX_FILE': 'ALT'}
CASES = {  # what happens before (by git), then the command under test
    'write-tree after read-tree': ([(['read-tree', 'v1'], ALT), (['update-index', '--add', '--cacheinfo', '100644,BLOB,k0/new'], ALT)], ['write-tree'], ALT),
    'write-tree, all folders changed': ([(['read-tree', 'v0'], ALT), (['update-index', '--force-remove', 'k0/f0'], ALT), (['update-index', '--force-remove', 'k1/f1'], ALT)], ['write-tree'], ALT),
    'write-tree, one folder complete': ([(['read-tree', 'v0'], ALT)] + [(['update-index', '--force-remove', f'k0/f{i}'], ALT) for i in (0, 2, 4)] + [(['update-index', '--add', '--cacheinfo', '100644,BLOB,k0/new'], ALT)], ['write-tree'], ALT), 'write-tree, nothing changed': ([(['read-tree', 'v0'], ALT)], ['write-tree'], ALT),
    'commit, nothing here': ([(['read-tree', 'v0'], {})], ['commit', '-qm', 'x'], {}),
    'read-tree': ([], ['read-tree', 'v0'], ALT), 'read-tree --reset': ([], ['read-tree', '--reset', 'v0'], ALT),
    'commit after removing': ([(['read-tree', 'v0'], {}), (['update-index', '--force-remove', 'k0/f0'], {})], ['commit', '-qm', 'x'], {}),
    'commit, spoken': ([(['read-tree', 'v0'], {})], ['commit', '-m', 'x'], {}), 'commit -a': ([], ['commit', '-qam', 'x'], {}), 'commit a path': ([], ['commit', '-qm', 'x', '--', 'top'], {}), 'commit --amend': ([], ['commit', '--amend', '--no-edit'], {}),
    'commit-tree': ([], ['commit-tree', 'v0^{tree}', '-m', 'x'], {}), 'commit-tree by name': ([], ['commit-tree', 'v1^{tree}', '-p', 'v0', '-m', 'x'], {}), 'update-ref': ([], ['update-ref', 'refs/x/y', 'v0'], {}), 'add': ([], ['add', '-A'], {}), 'add old content': ([], ['add', 'k0/f0'], {}),
    'checkout': ([(['checkout', '-q', '.'], {})], ['checkout', 'v0'], {}), 'checkout a branch': ([(['checkout', '-q', '.'], {})], ['checkout', '-q', '-b', 'mine', 'v1'], {}), 'switch back': ([(['checkout', '-q', '.'], {}), (['checkout', '-q', 'v1'], {})], ['switch', '-q', 'main'], {}), 'checkout -f': ([], ['checkout', '-q', '-f', 'v0'], {}),
    'restore': ([(['checkout', '-q', '.'], {})], ['restore', '--source', 'v0', '-SW', 'k0'], {}), 'checkout paths': ([(['checkout', '-q', '.'], {})], ['checkout', 'v0', '--', 'k1/f1'], {}), 'hash-object': ([], ['hash-object', '-w', '--stdin'], {}), 'write-tree --missing-ok': ([(['read-tree', 'v0'], ALT), (['update-index', '--force-remove', 'k0/f0'], ALT)], ['write-tree', '--missing-ok'], ALT)}
def case(x):
    (name, (before, cmd, more)), (kind, gone) = x; got = []
    for exe in (R, O):
        w = f'{d}/{kind.replace(":", "")}{"-gone" * gone}-{name.replace(" ", "-")}-{"r" if exe == R else "o"}'; git('clone', '-q', '--no-checkout', f'--filter={kind}', f'file://{s}', w); git('config', 'gc.auto', '0', cwd=w)
        v = lambda m: {k: w + '/.git/alt' for k in m}
        # The local work: one file, whatever the clone has.
        git('reset', '-q', cwd=w); put(w + '/top', 'mine') if cmd[0] in ('commit', 'add') else None; blob = git('hash-object', '-w', '--stdin', cwd=w, inp='new')[1].strip()
        if cmd[0] == 'add': put(w + '/k0/f0', 'old 0\n')
        for a, m in before: git(*[z.replace('BLOB', blob) for z in a], cwd=w, more=v(m))
        if gone: git('config', 'remote.origin.url', f'file://{d}/nowhere', cwd=w)
        r = git(*cmd, cwd=w, exe=exe, inp='old 0\n', more=v(more)); # Which of several missing objects `commit` asks for first is chance.
        any_ = (lambda t: re.sub('could not fetch [0-9a-f]{40}', 'could not fetch one', t)) if gone and cmd[0] == 'commit' else (lambda t: t)
        say = lambda t: any_('\n'.join(l for l in t.replace(w, 'W').splitlines() if not l.startswith(('remote:', 'Receiving', 'From'))))
        files = sorted((os.path.join(p, f)[len(w):], open(os.path.join(p, f)).read()) for p, ds, fs in os.walk(w) if '/.git' not in p for f in fs)
        got.append(((r[0], say(r[1]), say(r[2])), files, git('ls-files', '-s', cwd=w, more=v(more)), git('for-each-ref', cwd=w), git('rev-parse', 'HEAD', cwd=w), open(w + '/.git/HEAD').read(), git('fsck', cwd=w)[0], [l for l in git('rev-list', '--objects', '--all', '--missing=print', cwd=w)[1].splitlines() if l[0] == '?'].__len__(), [f for _, _, fs in os.walk(w + '/.git') for f in fs if 'lock' in f]))
    # Ours may fetch less, and leaves files alone where git has emptied them before it finds out that the remote is gone.
    a, b = (list(x) for x in got)
    if b[-2] > a[-2]: b[-2] = a[-2]
    if gone and cmd[0] in ('restore', 'checkout') and b[0][0] and not [f for f in b[1] if not f[1]]: b[1] = a[1]
    got = [tuple(a), tuple(b)]
    return None if got[0] == got[1] else f'DIFF {kind}{", remote gone" * gone}, {name}: ' + ' | '.join(f'{a} / {b}' for a, b in zip(*got) if a != b)[:600]
# Remotes that promise objects and don't deliver, as with a login that is missing or a line that is down.
SLOW = d + '/slow'; put(SLOW, '#!/bin/sh\nsleep 60\n'); DEAD = d + '/dead'; put(DEAD, '#!/bin/sh\necho "no login" >&2; exit 1\n'); os.chmod(SLOW, 0o755); os.chmod(DEAD, 0o755)
SAY = d + '/say'; put(SAY, f'#!/bin/sh\necho asked >>"$ASKED"; exec {R} upload-pack "$@"\n'); os.chmod(SAY, 0o755)
def poor(w, remotes):
    """A clone with the promisor remotes given, whose spare index needs contents that were never fetched."""
    git('clone', '-q', '--no-checkout', '--filter=blob:none', f'file://{s}', w); git('config', 'gc.auto', '0', cwd=w); git('reset', '-q', cwd=w); git('remote', 'remove', 'origin', cwd=w); git('update-ref', 'refs/heads/main', 'HEAD', cwd=w)
    for n, kind in enumerate(remotes):
        for k, v in (('url', f'file://{s}'), ('promisor', 'true'), ('partialclonefilter', 'blob:none'), ('fetch', f'+refs/heads/*:refs/remotes/r{n}/*'), ('uploadpack', {'good': SAY, 'dead': DEAD, 'slow': SLOW}[kind])): git('config', f'remote.r{n}.{k}', v, cwd=w)
    git('config', 'extensions.partialClone', 'r0', cwd=w); git('config', 'core.repositoryFormatVersion', '1', cwd=w)
    v = {'GIT_INDEX_FILE': w + '/.git/alt'}; git('read-tree', 'v0', cwd=w, more=v); git('update-index', '--force-remove', 'k0/f0', cwd=w, more=v); git('update-index', '--force-remove', 'k1/f1', cwd=w, more=v); return v
def lost(w): return [f for _, _, fs in os.walk(w + '/.git') for f in fs if 'lock' in f]
def remotes(kinds):
    got = []
    for exe in (R, O):
        w = f'{d}/hard-{"-".join(kinds)}-{"r" if exe == R else "o"}'; v = poor(w, kinds); r = git('write-tree', cwd=w, exe=exe, more={**v, 'ASKED': w + '-asked'})
        got.append((r[0], r[1], r[2].replace(w, 'W'), git('ls-files', '-s', cwd=w, more=v), git('for-each-ref', cwd=w), lost(w), os.path.exists(w + '-asked')))
    return None if got[0] == got[1] else f'DIFF remotes {kinds}: {got}'
def crowd(kinds, many=12):
    """Checkpoints of many worktrees need the same missing contents in the same moment."""
    w = f'{d}/crowd-{"-".join(kinds)}'; v = poor(w, kinds); want = git('write-tree', '--missing-ok', cwd=w, more=v)[1]; e = lambda k: {'GIT_INDEX_FILE': f'{w}/.git/alt{k}', 'ASKED': w + '-asked'}
    for k in range(many): shutil.copy(w + '/.git/alt', f'{w}/.git/alt{k}')
    shutil.rmtree(w + '/.git/objects/zz', ignore_errors=True)
    with cf.ThreadPoolExecutor(many) as pool: got = list(pool.map(lambda k: git('write-tree', cwd=w, exe=O if k % 3 else R, more=e(k)), range(many)))
    f = git('fsck', '--no-dangling', cwd=w); bad = [g for g in got if g[:2] != (0, want)]
    return None if not bad and not lost(w) and not f[0] else f'DIFF crowd {kinds}: {bad[:2]} {lost(w)} {f}'
def silent(sig):
    """The remote never answers and somebody gives up. The index is as it was, and only what git leaves is left:
    nothing after SIGTERM and SIGINT, its own lock after SIGKILL."""
    got = []
    for exe in (R, O):
        w = f'{d}/silent-{sig}-{"r" if exe == R else "o"}'; v = poor(w, ['slow']); index = open(w + '/.git/alt', 'rb').read()
        p = subprocess.Popen([exe, 'write-tree'], cwd=w, env={**env, **v}, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True); time.sleep(1.5)
        who = 'waits' if p.poll() is None else f'gone {p.communicate()}'; p.poll() is None and os.killpg(p.pid, sig); p.wait(); time.sleep(.1); left = lost(w); same = open(w + '/.git/alt', 'rb').read() == index
        for f in left: os.unlink(w + '/.git/' + f)
        git('config', 'remote.r0.uploadpack', SAY, cwd=w); got.append((who, p.returncode, left, same, git('write-tree', cwd=w, exe=exe, more={**v, 'ASKED': w + '-asked'})))
    # git leaves its lock behind when it is killed.
    if sig == signal.SIGKILL and not got[1][2]: got[0] = (*got[0][:2], [], *got[0][3:])
    return None if got[0] == got[1] and got[1][0] == 'waits' and got[1][3] and got[1][4][0] == 0 else f'DIFF silent {sig}: {got}'
if __name__ == '__main__':
    todo = [(c, (k, gone)) for c in CASES.items() for k in ('blob:none', 'tree:0') for gone in (False, True)]
    with cf.ThreadPoolExecutor(12) as pool:
        hard = [pool.submit(remotes, k) for k in (['good'], ['dead'], ['dead', 'good'], ['good', 'dead'], ['dead', 'dead'], ['dead', 'dead', 'good'])] + [pool.submit(crowd, k) for k in (['good'], ['dead', 'good'])] + [pool.submit(silent, k) for k in (signal.SIGTERM, signal.SIGKILL, signal.SIGINT)]
        bad = [b for b in pool.map(case, todo) if b] + [h.result() for h in hard if h.result()]
    print('\n'.join(b[:900] for b in bad)); print(f'same: {len(todo)} calls in partial clones and {len(hard)} with remotes that fail, {len(bad)} differences; {len(open(hand).read().splitlines())} handed to the original'); shutil.rmtree(d)
