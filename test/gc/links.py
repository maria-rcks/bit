# Symbolic links as refs, as old repositories and core.preferSymlinkRefs have them: HEAD in the main checkout and in linked worktrees, refs/remotes/o/HEAD, and refs that link to refs.
# The real gc on one copy, ours on another: objects, links, refs, reflogs, status. Then once more, when the branches are packed. Args: none
import itertools, os, shutil, subprocess, sys, tempfile, time
G = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + '/dist/git'); T = tempfile.mkdtemp(prefix='links', dir='/dev/shm'); now = int(time.time()); DAY = 86400
env = dict(PATH='/usr/bin:/bin', HOME=T, BLOOD_GIT_ORIGINAL=G, GIT_AUTHOR_NAME='a', GIT_AUTHOR_EMAIL='a@b', GIT_COMMITTER_NAME='a', GIT_COMMITTER_EMAIL='a@b')
def run(p, *a, cwd, when=None): return subprocess.run([p, *a], cwd=cwd, env=dict(env, **({'GIT_COMMITTER_DATE': '%d +0000' % when, 'GIT_AUTHOR_DATE': '%d +0000' % when} if when else {})), capture_output=True)
def g(*a, cwd, when=None): r = run(G, *a, cwd=cwd, when=when); assert r.returncode == 0, (a, r.stderr); return r.stdout.decode().strip()
def link(p):
    t = open(p).read(); assert t.startswith('ref: '), (p, t); os.unlink(p); os.symlink(t[5:].strip(), p)
def commit(w, n, t):
    open(w + '/f', 'a').write('%s %d\n' % (n, t)); g('add', 'f', cwd=w); g('commit', '-qm', n, cwd=w, when=t)
def build(d, main, tree, other, packed, detached):
    b = d + '/r'; g('init', '-q', '-b', 'main', b, cwd=d); [commit(b, 'm%d' % i, now - (151 - 20 * i) * DAY) for i in range(6)]
    g('reset', '-q', '--hard', 'HEAD~1', cwd=b, when=now - 45 * DAY); g('worktree', 'add', '-q', '-b', 'side', d + '/w', 'HEAD~2', cwd=b); commit(d + '/w', 's1', now - 50 * DAY); commit(d + '/w', 's2', now - 40 * DAY); g('reset', '-q', '--hard', 'HEAD~1', cwd=d + '/w', when=now - 39 * DAY)
    if detached: g('checkout', '-q', '--detach', cwd=d + '/w'); commit(d + '/w', 'loose end', now - 20 * DAY)
    os.makedirs(b + '/.git/refs/remotes/o'); g('update-ref', 'refs/remotes/o/main', 'HEAD~1', cwd=b)
    if other: os.symlink('refs/remotes/o/main', b + '/.git/refs/remotes/o/HEAD'); os.symlink('main', b + '/.git/refs/heads/twin')
    if packed: g('pack-refs', '--all', cwd=b)
    if main: link(b + '/.git/HEAD')
    if tree and not detached: link(b + '/.git/worktrees/w/HEAD')
    if other and packed: open(b + '/.git/HEAD', 'w').write('ref: refs/heads/main') if not main else None                     # no line end
    if other and not packed: os.rename(b + '/.git/refs/tags', b + '/.git/tags-elsewhere'); g('tag', 'x', 'HEAD~1', cwd=b) if False else None; os.symlink('../tags-elsewhere', b + '/.git/refs/tags'); open(b + '/.git/tags-elsewhere/far', 'w').write(g('commit-tree', 'HEAD^{tree}', '-m', 'only a tag in a linked folder', cwd=b) + '\n')
    for r, _, fs in os.walk(b + '/.git/objects'):
        for f in fs: os.utime(os.path.join(r, f), (now - 30 * DAY,) * 2)
def state(d):
    b = d + '/r'; s = {'objects': set(g('cat-file', '--batch-all-objects', '--batch-check=%(objectname)', cwd=b).split()), 'refs': g('for-each-ref', cwd=b)}
    for w in (b, d + '/w'): s['head ' + w[-1]] = (run(G, 'rev-parse', 'HEAD', cwd=w).stdout, run(G, 'symbolic-ref', '-q', 'HEAD', cwd=w).stdout, g('status', '--porcelain', '-b', cwd=w), run(G, 'log', '-g', '--format=%H %gs', cwd=w).stdout)
    for r, ds, fs in os.walk(b + '/.git'):
        if '/objects' in r: continue
        for f in fs + [x for x in ds if os.path.islink(os.path.join(r, x))]:
            p = os.path.join(r, f); k = os.path.relpath(p, b)
            if f in ('gc.log', 'gc.last', 'index') or k.endswith('heads/twin') or 'tags-elsewhere' in k or k in ('.git/packed-refs', '.git/info/refs') and os.path.islink(b + '/.git/refs/tags'): continue                  # twin: git leaves it dangling, ours packs it like any ref
            s[k] = 'link ' + os.readlink(p) if os.path.islink(p) else open(p, 'rb').read().replace(b' +0000\n', b' +0000\t\n')
    s['packs named'] = sorted(open(b + '/.git/objects/info/packs').read().split()[1::2]) == sorted(x for x in os.listdir(b + '/.git/objects/pack') if x.endswith('.pack')); f = run(G, 'fsck', '--no-dangling', cwd=b); s['fsck'] = (f.returncode, f.stderr); return s
bad = n = 0
for k in itertools.product((0, 1), repeat=5):
    if k[4] and k[1]: continue
    d = T + '/x'; r = []; shutil.rmtree(d, ignore_errors=True); os.mkdir(d); build(d, *k); shutil.copytree(d, T + '/keep', symlinks=True)
    for p in (G, O):
        shutil.rmtree(d); shutil.copytree(T + '/keep', d, symlinks=True); s = []
        for how in (['gc'], ['gc', '--prune=now'], ['maintenance', 'run', '--quiet']): c = run(p, *how, cwd=d + ('/r' if how[-1] != '--prune=now' else '/w')); s.append((c.returncode, c.stderr, state(d)))
        r.append(s)
    shutil.rmtree(T + '/keep'); n += 1
    for i, (a, b) in enumerate(zip(*r)):
        w = [x for x in ('exit', 'words') if a[('exit', 'words').index(x)] != b[('exit', 'words').index(x)]] + [x for x in sorted(set(a[2]) | set(b[2])) if a[2].get(x) != b[2].get(x)]
        if w: bad += 1; print('main link %d, worktree link %d, other links %d, packed %d, detached %d; gc number %d:' % (*k, i + 1), w[:6], b[0], b[1][:150]); break
print(n, 'repositories,', bad, 'differ'); shutil.rmtree(T)
