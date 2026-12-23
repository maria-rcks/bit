"""Short object names in messages: their length follows the number of objects, and with a multi-pack index git
counts some twice. Every command of ours that prints one, near the counts where the length changes."""
import os, shutil, subprocess, tempfile
home = os.path.expanduser('~'); R = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/dist/git'); d = tempfile.mkdtemp(prefix='names-', dir='/dev/shm'); hand = d + '/handoff'; open(hand, 'w').close(); bad = []; n = 0
env = {'PATH': os.environ['PATH'], 'HOME': d, 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_ORIGINAL': os.path.dirname(os.path.abspath(__file__)) + '/original.sh', 'HANDOFF': hand, **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'), ('DATE', '1700000000 +0000'))}}
def git(*a, cwd, exe=R, inp=None): r = subprocess.run([exe, *a], cwd=cwd, env=env, input=inp, capture_output=True); return r.returncode, r.stdout, r.stderr
CALLS = [c.split() for c in 'commit -m x|commit -am x|commit --amend --no-edit|checkout HEAD~1|checkout v0|checkout v0 .|checkout f|checkout --detach HEAD~1|checkout -b new v0|switch --detach v0|reset --hard HEAD~1|reset --hard|worktree add ../wt v0'.split('|')]
for count in (4000, 9000, 16370, 20000):
    for multi in (False, True):
        b = f'{d}/base'; shutil.rmtree(b, ignore_errors=True); git('init', '-q', '-b', 'main', b, cwd=d)
        for half in (0, 1):
            data = b''.join(b'blob\ndata %d\n%s\n' % (len(t), t) for t in (b'%d %d' % (half, i) for i in range(count // 2))); git('fast-import', '--quiet', cwd=b, inp=data)
        for c in range(3): open(b + '/f', 'w').write(str(c)); git('add', 'f', cwd=b); git('commit', '-qm', f'c{c}', cwd=b); git('tag', f'v{c}', cwd=b)
        if multi: git('repack', '-dq', cwd=b); git('multi-pack-index', 'write', cwd=b)
        open(b + '/f', 'w').write('mine'); git('add', 'f', cwd=b)
        for a in CALLS:
            got = []
            if a[0] in ('checkout', 'switch', 'worktree'): git('reset', '-q', '--hard', cwd=b); os.path.exists(b + '/.git/ORIG_HEAD') and os.unlink(b + '/.git/ORIG_HEAD')
            else: open(b + '/f', 'w').write('mine'); git('add', 'f', cwd=b)
            for exe in (R, O): w = f'{d}/t/w'; shutil.rmtree(d + '/t', ignore_errors=True); shutil.copytree(b, w, symlinks=True); r = git(*a, cwd=w, exe=exe); got.append((r, git('for-each-ref', cwd=w), git('status', '--porcelain', cwd=w)))
            n += 1
            if got[0] != got[1]: bad.append(f'DIFF {count} objects, multi-pack index {multi}, {" ".join(a)}: {got}')
print('\n'.join(x[:700] for x in bad[:8])); print(f'same: {n} messages with short names, {len(bad)} differences; {len(open(hand).read().splitlines())} handed to the original'); shutil.rmtree(d)
