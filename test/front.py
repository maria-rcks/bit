"""`-C` and `-c` before a writing command: ours answers, and a hand-over looks as if we were never there."""
import json, os, shutil, stat, subprocess, tempfile
home = os.path.expanduser('~'); R = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/dist/git'); d = tempfile.mkdtemp(prefix='front-', dir='/dev/shm'); bad = []; n = 0
spy = d + '/spy'; open(spy, 'w').write('#!/usr/bin/python3 -I\nimport json, os, sys\nprint(json.dumps([sys.argv[1:], os.getcwd(), sorted(os.environ.items())]))\n'); os.chmod(spy, 0o755)
base = {'PATH': os.environ['PATH'], 'HOME': d, 'GIT_CONFIG_NOSYSTEM': '1', **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'), ('DATE', '1700000000 +0000'))}}
def run(exe, *a, cwd=d, env={}): r = subprocess.run([exe, *a], cwd=cwd, env={**base, **env}, capture_output=True, text=True, stdin=subprocess.DEVNULL); return r.returncode, r.stdout, r.stderr
r = d + '/r'; os.makedirs(r + '/s'); run(R, 'init', '-q', '-b', 'main', r); open(r + '/s/f', 'w').write('1'); run(R, 'add', '-A', cwd=r); run(R, 'commit', '-qm', 'x', cwd=r); open(r + '/s/g', 'w').write('2')
old = {'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'core.abbrev', 'GIT_CONFIG_VALUE_0': '9'}
FRONT = ['-c', 'core.fsmonitor=false', '-c', 'sparse.expectFilesOutsideOfPatterns=false', '-c', 'core.fsync=objects,reference', '-c', 'core.fsyncMethod=fsync']
# Each of these ends at the original: its arguments, folder and environment must be the caller's.
for front in (['-C', r], ['-C', 'r', '-C', 's'], ['-c', 'core.eol=crlf', '-C', r], ['-C', r, *FRONT], ['-C', r, '-c', 'core.fsmonitor'], ['-C', r, '-c', 'bad'], ['-C', 'nowhere'], ['--git-dir', r + '/.git'], ['-C', '', '-C', r]):
    for cmd in (['add', '--edit', '.'], ['commit', '--patch'], ['checkout', '--patch'], ['write-tree', '--prefix=s/'], ['update-ref', '--stdin', '--batch-updates'], ['read-tree', '-m', 'HEAD']):
        for env in ({}, old, {'GIT_CONFIG_COUNT': 'x'}):
            if 'x' in env.values() or 'bad' in front or 'nowhere' in front: continue  # said here
            n += 1; got = run(O, *front, *cmd, env={**env, 'BLOOD_GIT_ORIGINAL': spy}); want = run(spy, *front, *cmd, env={**env, 'BLOOD_GIT_ORIGINAL': spy})
            if got != want: bad.append(f'DIFF hand-over {front} {cmd} {env}: {got} / {want}')
# These are answered here, with the settings in force, and equal git's.
def checkpoint(exe, w, env):
    """How a program saves a working tree: an index of its own, a tree, a commit and a ref."""
    e = {**env, 'GIT_INDEX_FILE': w + '-index', 'BLOOD_GIT_ORIGINAL': '/bin/false' if exe == O else R}; g = lambda *a: run(exe, '-C', w, *FRONT, *a, env=e)
    shutil.copy(w + '/.git/index', w + '-index'); out = [g('read-tree', '--reset', 'HEAD'), g('add', '-A', '--', '.')]; t = g('write-tree'); c = g('commit-tree', t[1].strip() or 'none', '-m', 'saved'); out += [t, c, g('update-ref', 'refs/saves/one', c[1].strip() or 'none')]
    return out, run(R, 'for-each-ref', cwd=w), run(R, 'ls-files', '-s', cwd=w, env={'GIT_INDEX_FILE': w + '-index'}), run(R, 'fsck', '--strict', cwd=w), run(R, 'status', '--porcelain', cwd=w)
for env in ({}, old, {'GIT_CONFIG_COUNT': ''}):
    both = []
    for exe in (R, O): w = d + '/w'; shutil.rmtree(w, ignore_errors=True); shutil.copytree(r, w); both.append(checkpoint(exe, w, env)); n += 1
    if both[0] != both[1]: bad.append(f'DIFF checkpoint {env}: {both}')
for front, cmd in ((['-c', 'user.name=Else'], ['commit', '--allow-empty', '-m', 'y']), (['-c', 'user.name=Else', '-c', 'core.logAllRefUpdates=false'], ['commit', '--allow-empty', '-qm', 'y']), (['-c', 'core.abbrev=14'], ['commit', '--allow-empty', '-m', 'y']), (['-c', 'advice.detachedHead=false'], ['checkout', 'HEAD~0'])):
    both = []
    for exe in (R, O):
        w = d + '/w'; shutil.rmtree(w, ignore_errors=True); shutil.copytree(r, w); e = {k: '' for k in ()}; b = {k: v for k, v in base.items() if k not in ('GIT_AUTHOR_NAME', 'GIT_COMMITTER_NAME')}
        q = subprocess.run([exe, '-C', w, *front, *cmd], env={**b, 'BLOOD_GIT_ORIGINAL': os.path.dirname(os.path.abspath(__file__)) + '/original.sh'}, capture_output=True, text=True); n += 1
        both.append((q.returncode, q.stdout, q.stderr, run(R, 'log', '--format=%H %an %cn', cwd=w), open(w + '/.git/logs/HEAD').read(), open(w + '/.git/HEAD').read()))
    if both[0] != both[1]: bad.append(f'DIFF {front} {cmd}: {both}')
print('\n'.join(b[:900] for b in bad[:8])); print(f'same: {n} calls with options in front, {len(bad)} differences'); shutil.rmtree(d)
