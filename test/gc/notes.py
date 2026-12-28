"""Files that unfinished operations leave behind (`MERGE_HEAD`, `AUTO_MERGE` and so on), and trees that name files which were never fetched. gc has to go on where git does, keep what is here, and say who names what is missing where it stops. Args: none. BIT names the program."""
import os, shutil, subprocess, sys, tempfile, time
G = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + '/dist/git'); T = tempfile.mkdtemp(prefix='notes', dir='/dev/shm'); os.mkdir(T + '/home'); old = int(time.time()) - 200 * 86400; NONE = 'a56e' + '1' * 36
env = dict(PATH='/usr/bin:/bin', HOME=T + '/home', BLOOD_GIT_ORIGINAL=T + '/orig', HANDOFF=T + '/handed', **{'GIT_%s_%s' % (w, k): v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'), ('DATE', '%d +0000' % old))})
open(T + '/orig', 'w').write('#!/bin/sh\necho "$@" >> "$HANDOFF"\nexec %s "$@"\n' % G); os.chmod(T + '/orig', 0o755)
def run(d, *a, p=G, inp=None, **more): return subprocess.run([p, *a], cwd=d, env={**env, **more}, capture_output=True, text=True, input=inp)
def g(d, *a, **k): r = run(d, *a, **k); assert r.returncode == 0, (a, r.stderr); return r.stdout.strip()
def objects(d): return set(run(d, 'cat-file', '--batch-all-objects', '--batch-check=%(objectname)', GIT_NO_LAZY_FETCH='1').stdout.split())
def age(d): [os.utime(r + '/' + f, (old, old)) for r, _, fs in os.walk(d + '/.git/objects') for f in fs]
bad = n = 0
def check(name, ok, *more):
    global bad, n; n += 1
    if not ok: bad += 1; print('WRONG', name, *more)
def both(name, d, keeps=(), same=True):
    """gc by git and by ours on copies: the same exit status, and ours has all that git kept and all of `keeps`."""
    age(d); res = []
    for w, p in (('git', G), ('ours', O)): c = d + '-' + w; shutil.copytree(d, c, symlinks=True); r = run(c, 'gc', '--quiet', p=p); res.append((r.returncode, objects(c), r.stderr))
    handed = os.path.exists(T + '/handed') and any(l.startswith('gc') for l in open(T + '/handed')); (a, x, _), (b, y, e) = res
    if same: check(name, (a == 0) == (b == 0), 'exit', a, b, e); check(name, not x - y, 'ours lost', len(x - y)); check(name, not handed, 'went to the original')
    check(name, set(keeps) <= y or b, 'gone:', set(keeps) - y); os.path.exists(T + '/handed') and os.replace(T + '/handed', T + '/handed.old'); return b, e
S = T + '/server'; os.mkdir(S); g(S, 'init', '-q', '-b', 'main'); os.mkdir(S + '/d')
for i in range(6): open(S + '/d/f%d' % i, 'w').write('%d\n' % i); open(S + '/g', 'w').write('%d%d\n' % (i, i)); g(S, 'add', '-A'); g(S, 'commit', '-qm', 'c%d' % i)
for k in ('uploadpack.allowFilter', 'uploadpack.allowAnySHA1InWant'): g(S, 'config', k, 'true')
for f in ('MERGE_HEAD', 'CHERRY_PICK_HEAD', 'REVERT_HEAD', 'REBASE_HEAD', 'BISECT_HEAD', 'AUTO_MERGE', 'rebase-merge/orig-head', 'rebase-merge/autostash'):
    for tree in (False, True):
        for what in ('gone', 'here', 'half', 'odd', 'folder'):
            d = f'{T}/{f.replace("/", "_")}-{tree:d}-{what}'; shutil.copytree(S, d); at = d + '/.git'; hard = '/' in f
            if tree: g(d, 'worktree', 'add', '-q', '--detach', '../' + os.path.basename(d) + '-tree'); at += '/worktrees/' + os.listdir(at + '/worktrees')[0]
            blob = g(d, 'hash-object', '-w', '--stdin', inp='only ' + f); t = g(d, 'mktree', '--missing', inp=f'100644 blob {blob}\ta\n' + (f'100644 blob {NONE}\tb\n' if what == 'half' else '')); c = g(d, 'commit-tree', t, '-m', 'x')
            text = {'gone': NONE + '\n', 'odd': 'nothing\n'}.get(what, (t if f == 'AUTO_MERGE' else c) + '\n'); os.makedirs(os.path.dirname(at + '/' + f), exist_ok=True); os.mkdir(at + '/' + f) if what == 'folder' else open(at + '/' + f, 'w').write(text)
            code, said = both((f, tree, what), d, [t, blob] if what in ('here', 'half') and not hard else [], same=not hard)
            if not hard: check((f, tree, what), (what == 'gone' and f not in ('AUTO_MERGE', 'BISECT_HEAD')) == (f in said and NONE in said and len(said.splitlines()) == 1), said)
            if what == 'folder' and hard: continue
            if hard and what == 'gone': check((f, tree), code and NONE in said, code, said)
# Log entries without a message, which git's gc ends with a tab even when none of them goes.
d = T + '/logs'; shutil.copytree(S, d); now = '%d +0000' % (time.time() - 5); [g(d, 'update-ref', '--create-reflog', 'refs/heads/y', x, GIT_COMMITTER_DATE=now) for x in ('HEAD', 'HEAD~1', 'HEAD~2')]; g(d, 'update-ref', '-m', 'said', 'refs/heads/y', 'HEAD', GIT_COMMITTER_DATE=now); got = []
for w, p in (('git', G), ('ours', O)): e = d + '-' + w; shutil.copytree(d, e); run(e, 'gc', '--quiet', p=p); got.append(open(e + '/.git/logs/refs/heads/y').read())
check('logs without messages', got[0] == got[1] and got[0].count('\t') == 4, got)
# Rewriting a missing tab must not expire stashes along with ordinary branch entries.
d = T + '/stashes'; shutil.copytree(S, d); stashes = []
for i, days in enumerate((210, 190, 95, 40, 2, 1)):
    when = '%d +0000' % (time.time() - days * 86400)
    open(d + '/g', 'w').write('change %d\n' % i)
    stashes.append(g(d, 'stash', 'create', GIT_COMMITTER_DATE=when))
    message = ['-m', 'entry %d' % i] if i % 2 else []
    for ref, oid in (('refs/stash', stashes[-1]), ('refs/heads/y', 'HEAD~%d' % (5 - i))):
        g(d, 'update-ref', '--create-reflog', *message, ref, oid, GIT_COMMITTER_DATE=when)
age(d)
for policy, remaining in (('default', 3), ('now', 0), ('never', 6)):
    got = []
    for w, p in (('git', G), ('ours', O)):
        e = d + '-' + policy + '-' + w; shutil.copytree(d, e)
        if policy != 'default':
            for key in ('gc.reflogExpire', 'gc.reflogExpireUnreachable'): g(e, 'config', key, policy)
        if os.path.exists(T + '/handed'): os.unlink(T + '/handed')
        for turn in range(2):
            r = run(e, 'gc', '--quiet', '--prune=now', p=p)
            check((policy, w, turn), (r.returncode, r.stdout, r.stderr) == (0, '', ''), r.stderr)
            check((policy, w, turn, 'stash tip'), g(e, 'rev-parse', 'refs/stash') == stashes[-1])
            check((policy, w, turn, 'stash list'), g(e, 'stash', 'list', '--format=%H').splitlines() == stashes[::-1])
            check((policy, w, turn, 'reachable'), set(stashes) <= set(g(e, 'rev-list', '--all', '--reflog').splitlines()))
        got.append([open(e + '/.git/logs/refs/' + name, 'rb').read() for name in ('stash', 'heads/y')])
        check((policy, w, 'branch expiry'), len(got[-1][1].splitlines()) == remaining)
    check((policy, 'reflog bytes'), got[0] == got[1])
    check((policy, 'native gc'), not os.path.exists(T + '/handed') or not any('gc' in line.split() for line in open(T + '/handed')))
# A tree of our own that names a file nobody promised, and one that names a file only the server has.
for what in ('lost', 'lost and packed', 'promised', 'promised and packed', 'made up', 'made up and packed'):
    d = T + '/t-' + what.replace(' ', '-'); g(T, 'clone', '-q', '--no-local', *(['--filter=blob:none', '--no-checkout'] if 'lost' not in what else []), 'file://' + S, d)
    b = NONE if 'promised' not in what else g(d, 'rev-parse', 'HEAD:g'); sub = g(d, 'mktree', '--missing', inp=f'100644 blob {b}\tz\n'); t = g(d, 'mktree', '--missing', inp=f'040000 tree {sub}\tdeep\n'); c = g(d, 'commit-tree', t, '-p', 'HEAD', '-m', 'mine'); top = g(d, 'commit-tree', 'HEAD^{tree}', '-p', c, '-m', 'later'); g(d, 'update-ref', 'refs/heads/mine', top)
    if 'packed' in what: g(d, 'pack-objects', '-q', '.git/objects/pack/pack', inp='\n'.join((sub, t, c, top)) + '\n'); g(d, 'prune-packed')
    r = {}; age(d)
    for w, p in (('git', G), ('ours', O)): e = d + '-' + w; shutil.copytree(d, e, symlinks=True); x = run(e, 'gc', '--quiet', p=p); r[w] = x.returncode, objects(e), x.stderr
    print(f"{what}: git {r['git'][0]} {r['git'][2].strip()[:90]!r}, ours {r['ours'][0]} {r['ours'][2].strip()[:400]!r}")
    check(what, {sub, t, c, top} <= r['ours'][1], 'objects gone')
    if 'lost' in what: check(what, r['ours'][0] and all(x in r['ours'][2] for x in (NONE, sub)), 'the words')
    else: check(what, r['ours'][0] == 0, r['ours'][2])
print(f'{n} checks, {bad} wrong'); shutil.rmtree(T); sys.exit(bad > 0)
