"""core.fsync and core.fsyncMethod: for each value, our commands flush what git flushes, and answer the same. They may flush more, as a folder after a rename, and wait for the disk where git only starts to write."""
import collections, os, re, shutil, subprocess, tempfile
home = os.path.expanduser('~'); R = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/dist/git'); d = tempfile.mkdtemp(prefix='fs-', dir='/dev/shm'); hand = d + '/handoff'; open(hand, 'w').close()
env = {'PATH': os.environ['PATH'], 'HOME': d, 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_ORIGINAL': os.path.dirname(os.path.abspath(__file__)) + '/original.sh', 'HANDOFF': hand, **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'), ('DATE', '1700000000 +0000'))}}
def run(*a, cwd): return subprocess.run(a, cwd=cwd, env=env, capture_output=True, text=True)
b = d + '/b'; os.mkdir(b); run(R, 'init', '-q', '-b', 'main', cwd=b); open(b + '/a', 'w').write('1'); run(R, 'add', '-A', cwd=b); run(R, 'commit', '-qm', '1', cwd=b); run(R, 'branch', 'gone', cwd=b); run(R, 'pack-refs', '--all', cwd=b)
for i in range(3): open(f'{b}/n{i}', 'w').write(f'new {i}')
tree = run(R, 'rev-parse', 'HEAD^{tree}', cwd=b).stdout.strip()
def kinds(log):
    out = collections.Counter()
    for l in open(log, errors='replace'):
        m = re.search(r'(?:fsync|fdatasync|sync_file_range)\((\d+)<([^>]*)>', l)
        if m and not os.path.isdir(m[2]) and 'bulk_fsync_' not in m[2]: p = m[2].split('/.git/')[-1]; out['object' if p.startswith('objects/') else 'packed-refs' if p.startswith('packed-refs') else 'ref' if p.startswith('refs/') or p.startswith('HEAD') else 'index'] += 1
    return out
bad = n = 0
for value in (None, 'objects,reference', 'all', 'none', 'loose-object', 'index', 'added', 'committed,-loose-object', '-reference, all', 'reference', 'obj', 'all,none', 'bogus', '', 'none,index', 'bogus,index', 'index,-,reference', '-objects'):
    for method in (None, 'fsync', 'writeout-only', 'batch', 'bogus'):
        for cmd in (['add', '-A'], ['write-tree'], ['commit-tree', tree, '-m', 'x'], ['update-ref', 'refs/x', 'main'], ['update-ref', '-d', 'refs/heads/gone'], ['read-tree', '--reset', 'HEAD']):
            got = []; n += 1
            for exe in (R, O):
                w = d + '/w'; shutil.rmtree(w, ignore_errors=True); shutil.copytree(b, w); cmd[0] == 'write-tree' and run(R, 'add', 'n0', cwd=w)
                for k, v in (('core.fsync', value), ('core.fsyncMethod', method)): v is not None and run(R, 'config', k, v, cwd=w)
                r = run('strace', '-y', '-f', '-o', d + '/log', exe, *cmd, cwd=w); got.append((r.returncode, r.stdout, r.stderr, kinds(d + '/log')))
            if got[0][:3] != got[1][:3] or got[0][3] - got[1][3]: bad += 1; print('DIFF', value, method, cmd, got)
# Ours alone: with refs to be flushed, the line in the reflog is on the disk before the ref has its new name, and a reflog that is written anew before it has its own.
for cmd, log, ref in ((['stash', '-q'], 'logs/refs/stash', 'refs/stash'), (['stash', 'drop', '-q', 'stash@{1}'], 'logs/refs/stash.lock', 'logs/refs/stash'), (['stash', 'pop', '-q'], 'logs/refs/stash.lock', 'logs/refs/stash'), (['commit', '-qam', 'x'], 'logs/refs/heads/main', 'refs/heads/main'), (['commit', '-qam', 'x'], 'logs/HEAD', 'refs/heads/main')):
    for value in ('committed', 'none'):
        w = d + '/w'; shutil.rmtree(w, ignore_errors=True); shutil.copytree(b, w); run(R, 'config', 'core.fsync', value, cwd=w); n += 1
        for k in range(3 if cmd[0] == 'stash' and len(cmd) > 2 else 1): open(w + '/a', 'w').write(f'again {k}'); cmd[0] == 'stash' and len(cmd) > 2 and run(R, 'stash', '-q', cwd=w)
        open(w + '/n9', 'w').write('x'); len(cmd) > 2 and cmd[1] == 'drop' or open(w + '/a', 'a').write(''); r = run('strace', '-y', '-f', '-o', d + '/log', O, *cmd, cwd=w); lines = open(d + '/log', errors='replace').read().splitlines()
        flushed = next((i for i, l in enumerate(lines) if re.search(r'f(data)?sync\(\d+<[^>]*/\.git/' + (re.escape(log) if not log.endswith('.lock') else r'logs/refs/\.?[^/>]*\.lock') + '>', l)), None); named = next((i for i, l in enumerate(lines) if 'rename' in l and l.split('"')[-2].endswith('.git/' + ref)), None)
        if r.returncode or named is None or (value == 'none') != (flushed is None) or flushed is not None and flushed > named: bad += 1; print('DIFF ours', value, cmd, r.returncode, r.stderr, log, flushed, named)
print(f'same: {n} fsync cases, {bad} differences; {len(open(hand).read().splitlines())} handed to the original'); shutil.rmtree(d)
