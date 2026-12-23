"""The last step of a clone: ours fills an empty working tree as `git clone` does. Files, modes, index, status, refs, reflogs."""
import concurrent.futures as cf, os, random, shutil, subprocess, tempfile
home = os.path.expanduser('~'); R = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/dist/git'); d = tempfile.mkdtemp(prefix='pop-', dir='/dev/shm')
env = {'PATH': os.environ['PATH'], 'HOME': d, 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_ORIGINAL': '/bin/false', **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'), ('DATE', '1700000000 +0000'))}}
def git(*a, cwd=d, exe=R): r = subprocess.run([exe, *a], cwd=cwd, env=env, capture_output=True, text=True, errors='replace'); return r.returncode, r.stdout, r.stderr
def view(w):
    out = {}
    for p, ds, fs in os.walk(w):
        if '.git' in ds and p == w: ds.remove('.git')
        for x in ds + fs: q = f'{p}/{x}'; s = os.lstat(q); out[q[len(w):]] = (oct(s.st_mode), os.readlink(q) if os.path.islink(q) else open(q, 'rb').read() if os.path.isfile(q) else '')
    ext = subprocess.run([R, 'ls-files', '-s', '-v'], cwd=w, env=env, capture_output=True).stdout; ind = open(w + '/.git/index', 'rb').read() if os.path.exists(w + '/.git/index') else b''; i = ind.rfind(b'TREE')
    return {**out, 'index': ext, 'cached tree': ind[i:-20] if i > 0 else b'', 'status': git('status', '--porcelain', cwd=w), 'refs': git('for-each-ref', cwd=w), 'left': sorted(f for f in os.listdir(w + '/.git')), 'logs': {f: open(w + '/.git/logs/' + f).read() for f in ('HEAD',) if os.path.exists(w + '/.git/logs/' + f)}, 'HEAD': open(w + '/.git/HEAD').read(), 'fsck': git('fsck', cwd=w)[0]}
def case(seed):
    r = random.Random(seed); s = f'{d}/{seed}/s'; git('init', '-q', '-b', 'main', s); kind = r.choice(['plain'] * 4 + ['crlf', 'filter', 'ident', 'submodule', 'empty'])
    for c in range(r.randint(1, 3)):
        for _ in range(r.randint(1, 40)):
            p = s + '/' + '/'.join(r.choice(['a', 'b', 'c d', 'é', 'x.bat', 'long-name-here', '.hid']) + str(depth) for depth in range(r.randint(1, 4)))
            try: os.makedirs(os.path.dirname(p), exist_ok=True); x = r.random(); os.symlink(r.choice(['a0', 'nowhere']), p) if x < .08 else open(p, 'wb').write(r.choice([b'', b'one\n', b'one\r\ntwo\n', b'b\0in', r.randbytes(r.randint(1, 90000)), b'line\n' * r.randint(1, 9000)])); x > .9 and os.chmod(p, 0o755)
            except OSError: pass
        if kind == 'crlf': open(s + '/.gitattributes', 'w').write('* text=auto eol=lf\n*.bat* text eol=crlf\n')
        if kind in ('filter', 'ident'): open(s + '/.gitattributes', 'w').write('a0 ' + ('filter=nope\n' if kind == 'filter' else 'ident\n'))
        git('add', '-A', cwd=s); git('commit', '-qm', f'c{c}', '--allow-empty', cwd=s)
    if kind == 'submodule': [git('update-index', '--add', '--cacheinfo', '160000,' + git('rev-parse', 'HEAD', cwd=s)[1].strip() + ',' + sub, cwd=s) for sub in ['sub', *['deep/er/sub'] * (r.random() < .5)]]; git('commit', '-qm', 'sub', cwd=s)
    if r.random() < .5: git('gc', '-q', cwd=s)
    w = [f'{d}/{seed}/{k}/w' for k in 'ro']; git('clone', '-q', s, w[0]); git('clone', '-q', '-n', s, w[1]); before = view(w[1]); x = git('blood-populate', cwd=w[1], exe=O); a, b = view(w[0]), view(w[1]); shutil.rmtree(f'{d}/{seed}')
    # Handed over: nothing may have changed.
    if x[0] == 3: return ('passed', kind) if before == b else ('DIFF', f'seed {seed} {kind}: changed something before it gave up')
    if x[0] or a != b: return 'DIFF', f'seed {seed} {kind}: {x} ' + str([(k, str(a.get(k))[:120], str(b.get(k))[:120]) for k in {**a, **b} if a.get(k) != b.get(k)][:3])
    return 'same', kind
with cf.ThreadPoolExecutor(14) as pool: got = list(pool.map(case, range(260)))
bad = [t for k, t in got if k == 'DIFF']; print('\n'.join(b[:700] for b in bad[:8])); passed = [t for k, t in got if k == 'passed']
print(f'same: {len(got)} clones filled, {len(bad)} differences; {len(passed)} left to the original: {sorted(set(passed))}'); shutil.rmtree(d)
