# Work older than two weeks hangs on one root, and that root is damaged. Every root with every kind of damage, for gc and the commands beside it.
# Ours has to stop with 128 and leave every byte of .git alone; where git stops too, with git's words. Args: [command words...] (default gc)
import hashlib, os, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
CMD = sys.argv[1:] or ['gc']; G = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + '/dist/git')
TOP = tempfile.mkdtemp(prefix='torn', dir='/dev/shm'); H = TOP + '/home'; os.mkdir(H); old = int(time.time()) - 200 * 86400
env = dict(PATH='/usr/bin:/bin', HOME=H, BLOOD_GIT_ORIGINAL=G, GIT_AUTHOR_NAME='a', GIT_AUTHOR_EMAIL='a@b', GIT_COMMITTER_NAME='a', GIT_COMMITTER_EMAIL='a@b', GIT_AUTHOR_DATE='%d +0000' % old, GIT_COMMITTER_DATE='%d +0000' % old)
def run(p, *a, cwd, inp=None): return subprocess.run([p, *a], cwd=cwd, env=env, capture_output=True, input=inp)
def g(*a, cwd, inp=None):
    p = run(G, *a, cwd=cwd, inp=inp); assert p.returncode == 0, (a, p.stderr); return p.stdout.decode().strip()
def lone(b, text):          # a commit that nothing names yet
    o = g('hash-object', '-w', '--stdin', cwd=b, inp=text.encode()); t = g('mktree', cwd=b, inp=('100644 blob %s\tf\n' % o).encode()); return g('commit-tree', t, '-m', text, cwd=b), o
def put(p, s): os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').write(s)
def base(d):
    b = d + '/r'; g('init', '-q', '-b', 'main', b, cwd=d); put(b + '/a', '1'); g('add', 'a', cwd=b); g('commit', '-qm', '1', cwd=b); g('worktree', 'add', '-q', '-b', 'side', d + '/w', cwd=b); return b
W = '.git/worktrees/w/'
def f_ref(b, c, o): put(b + '/.git/refs/heads/work', c + '\n'); return '.git/refs/heads/work'
def f_deep(b, c, o): put(b + '/.git/refs/remotes/o/deep/x', c + '\n'); return '.git/refs/remotes/o/deep/x'
def f_packed(b, c, o): g('update-ref', 'refs/heads/work', c, cwd=b); g('pack-refs', '--all', cwd=b); return '.git/packed-refs'
def f_head(b, c, o): g('update-ref', '--no-deref', 'HEAD', c, cwd=b); shutil.rmtree(b + '/.git/logs'); return '.git/HEAD'
def f_whead(b, c, o): g('update-ref', '--no-deref', 'HEAD', c, cwd=b + '/../w'); os.unlink(b + '/' + W + 'logs/HEAD'); return W + 'HEAD'
def f_wref(b, c, o): put(b + '/' + W + 'refs/bisect/bad', c + '\n'); return W + 'refs/bisect/bad'
def f_index(b, c, o): g('update-index', '--add', '--cacheinfo', '100644,%s,staged' % o, cwd=b); return '.git/index'
def f_windex(b, c, o): g('update-index', '--add', '--cacheinfo', '100644,%s,staged' % o, cwd=b + '/../w'); return W + 'index'
def line(c): return '%s %s a <a@b> %d +0000\tcommit: x\n' % ('0' * 40, c, time.time() - 86400)
def f_log(b, c, o): put(b + '/.git/logs/HEAD', line(c) + line(c)[:-1] + ' again\n'); return '.git/logs/HEAD'
def f_blog(b, c, o): put(b + '/.git/logs/refs/heads/main', line(c) + line(c)[:-1] + ' again\n'); return '.git/logs/refs/heads/main'
def f_wlog(b, c, o): put(b + '/' + W + 'logs/HEAD', line(c) + line(c)[:-1] + ' again\n'); return W + 'logs/HEAD'
def state(n):
    def f(b, c, o): put(b + '/.git/' + n, c + '\n'); return '.git/' + n
    return f
def f_shallow(b, c, o): put(b + '/.git/shallow', g('rev-parse', 'HEAD', cwd=b) + '\n'); put(b + '/.git/refs/heads/work', c + '\n'); return '.git/shallow'
def f_alt(b, c, o):
    d = os.path.dirname(b); g('clone', '-q', '--bare', b, d + '/lend', cwd=d); put(b + '/.git/objects/info/alternates', d + '/lend/objects\n'); put(b + '/.git/refs/heads/work', c + '\n'); return '.git/objects/info/alternates'
def f_lent(b, c, o):        # only a reflog leads to the work, through a commit that another folder lends
    d = os.path.dirname(b); g('clone', '-q', '--bare', b, d + '/lend', cwd=d); alt = '.git/objects/info/alternates'
    put(d + '/lend/objects/info/alternates', b + '/.git/objects\n'); L = g('commit-tree', g('rev-parse', c + '^{tree}', cwd=b), '-p', c, '-m', 'lent', cwd=d + '/lend'); os.unlink(d + '/lend/objects/info/alternates')
    put(b + '/' + alt, d + '/lend/objects\n'); put(b + '/.git/logs/HEAD', line(L)); return alt
ROOTS = dict(lent=f_lent, ref=f_ref, deep=f_deep, packed=f_packed, HEAD=f_head, wHEAD=f_whead, wref=f_wref, index=f_index, windex=f_windex, log=f_log, branchlog=f_blog, wlog=f_wlog, shallow=f_shallow, alternates=f_alt)
def f_cdir(b, c, o): f_whead(b, c, o); return W + 'commondir'
def f_gdir(b, c, o): f_whead(b, c, o); return W + 'gitdir'
ROOTS.update(commondir=f_cdir, gitdir=f_gdir)
NOTES = 'MERGE_HEAD', 'CHERRY_PICK_HEAD', 'REVERT_HEAD', 'REBASE_HEAD', 'BISECT_HEAD', 'AUTO_MERGE'
for n in (*NOTES, 'rebase-merge/orig-head', 'rebase-merge/autostash', 'rebase-apply/orig-head', 'rebase-apply/autostash'): ROOTS[n] = state(n)
def w(p, s): os.makedirs(os.path.dirname(p), exist_ok=True); os.path.exists(p) and os.chmod(p, 0o644); open(p, 'wb').write(s)
def rd(p): return open(p, 'rb').read()
HURT = {'empty': lambda p: w(p, b''), 'half': lambda p: w(p, rd(p)[:len(rd(p)) // 2]), 'last bytes gone': lambda p: w(p, rd(p)[:-9]), 'zeros': lambda p: w(p, b'\0' * len(rd(p))), 'zero tail': lambda p: w(p, rd(p)[:-6] + b'\0' * 6), 'garbage': lambda p: w(p, b'\x93garbage\n' * 4), 'no permission': lambda p: os.chmod(p, 0), 'folder closed': lambda p: os.chmod(os.path.dirname(p), 0), 'folder not listed': lambda p: os.chmod(os.path.dirname(p), 0o311), 'lender gone': lambda p: os.rename(rd(p).decode().strip()[:-8], rd(p).decode().strip()[:-8] + '.away')}
def snap(b):
    s = {}
    for d, ds, fs in os.walk(b + '/.git'):
        for f in fs:
            p = os.path.join(d, f)
            try: s[os.path.relpath(p, b)] = hashlib.sha1(rd(p)).hexdigest() + str(os.stat(p).st_mtime_ns)
            except PermissionError: s[os.path.relpath(p, b)] = 'closed'
    return s
def free(b): subprocess.run(['chmod', '-R', 'u+rwX', b])
def case(k):
    root, hurt = k; d = tempfile.mkdtemp(dir=TOP); b = base(d); c, o = lone(b, 'only here'); p = b + '/' + ROOTS[root](b, c, o); have = [c, o] if 'index' not in root else [o]
    for a, _, fs in os.walk(b + '/.git/objects'):
        for f in fs: os.utime(os.path.join(a, f), (time.time() - 40 * 86400,) * 2)
    in_git = os.path.dirname(p) == b + '/.git'
    if hurt.startswith('folder') and in_git: return None                       # the whole repository is closed then
    if hurt == 'lender gone' and root not in ('lent', 'alternates'): return None
    if 'log' in root and hurt == 'empty': return None                          # git leaves empty logs behind itself, so nothing is wrong with one
    good = rd(p); HURT[hurt](p); r = []; keep = d + '/keep'; subprocess.run(['cp', '-a', b, keep], capture_output=True)
    for prog in (O, G):                                                       # ours first, in the same place; git on the same bytes after it
        before = snap(b); x = run(prog, *CMD, cwd=b); after = snap(b); free(b); hurt_now = rd(p) if os.path.exists(p) else b''; w(p, good); left = all(run(G, 'cat-file', '-e', y, cwd=b).returncode == 0 for y in have); w(p, hurt_now)
        r.append((x.returncode, x.stderr.decode(errors='replace'), before == after, left))
        if prog == O and not (before == after): shutil.rmtree(b); subprocess.run(['cp', '-a', keep, b], capture_output=True); 
        if prog == O and hurt in ('no permission', 'folder closed', 'folder not listed'): HURT[hurt](p)
    free(d); shutil.rmtree(d); return k, r
bad = n = gitgoes = gitloses = 0; ks = [(a, h) for a in ROOTS for h in HURT]
with ThreadPoolExecutor(14) as ex:
    for z in ex.map(case, ks):
        if not z: continue
        n += 1; (root, hurt), (o, gg) = z; why = []
        read_all = o[0] == 0 and o[3] and hurt == 'folder not listed'              # every file in it was still readable by name
        if read_all or root == 'alternates' and hurt in ('empty', 'lender gone') and o[3]: continue  # nothing borrowed was needed, so an empty file is fine
        if root in NOTES:                                                         # git's gc doesn't read these: ours goes on too, and keeps what git keeps
            if o[0] == 128 and o[2] and hurt in ('no permission', 'folder closed', 'folder not listed'): continue  # what can't be read stops it, unharmed
            if o[0] != gg[0] or gg[3] and not o[3]: bad += 1; print(root, hurt, 'exit', o[0], gg[0], 'kept', o[3], gg[3])
            continue
        if o[0] != 128: why.append('exit %d' % o[0])
        if not o[2]: why.append('changed .git')
        if not o[3]: why.append('LOST')
        if gg[0] == 128 and gg[1] != o[1] and not hurt.startswith('folder'): why.append('words')
        if gg[0] != 128: gitgoes += 1
        if not gg[3]: gitloses += 1
        if why: bad += 1; print('%-24s %-18s %s | git %d%s | %s | %s' % (root, hurt, ', '.join(why), gg[0], ' LOST' if not gg[3] else '', o[1][:150].replace('\n', '/'), gg[1][:150].replace('\n', '/')))
print(' '.join(CMD), ':', n, 'cases,', bad, 'wrong; git itself goes on in', gitgoes, 'and loses the work in', gitloses); shutil.rmtree(TOP)
