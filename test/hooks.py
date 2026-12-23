"""Hooks: every place core.hooksPath can point to, with and without the hook, for each command that
changes the index or a ref. Compares what the hook heard, and that we answer when there is none."""
import os, shutil, subprocess, tempfile
home = os.path.expanduser('~'); R = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/dist/git'); d = tempfile.mkdtemp(prefix='hk-', dir='/dev/shm'); hand = d + '/handoff'
env = {'PATH': os.environ['PATH'], 'HOME': d, 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_ORIGINAL': os.path.dirname(os.path.abspath(__file__)) + '/original.sh', 'HANDOFF': hand, 'HEARD': d + '/heard', **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'), ('DATE', '1700000000 +0000'))}}
def git(*a, cwd, exe=R): r = subprocess.run([exe, *a], cwd=cwd, env=env, capture_output=True, text=True); return r.returncode, r.stdout, r.stderr
def take(p): t = open(p).read() if os.path.exists(p) else ''; t and os.unlink(p); return t
b = d + '/b'; os.makedirs(b + '/s'); git('init', '-q', '-b', 'main', cwd=b); open(b + '/s/f', 'w').write('1'); git('add', '-A', cwd=b); git('commit', '-qm', '1', cwd=b); open(b + '/s/f', 'w').write('22'); git('commit', '-qam', '2', cwd=b); git('tag', 'old', 'HEAD~', cwd=b); open(b + '/new', 'w').write('n'); git('add', 'new', cwd=b); open(b + '/later', 'w').write('l')
bad = n = 0
for where, path in ((None, '.git/hooks'), ('.hooks/_', '.hooks/_'), (d + '/abs', d + '/abs'), ('~/tilde', d + '/tilde'), ('gone', None)):
    for hook in (None, 'post-index-change', 'reference-transaction', 'pre-commit'):
        for mode in ((0o755, 0o644) if hook else (0,)):
            for cmd in (['add', '-A'], ['write-tree'], ['read-tree', 'old'], ['update-ref', 'refs/heads/x', 'old'], ['update-ref', '-d', 'refs/heads/main']):
                got = []; n += 1
                for exe in (R, O):
                    w = d + '/w'; shutil.rmtree(w, ignore_errors=True); shutil.copytree(b, w); take(hand); take(d + '/heard')
                    if where: git('config', 'core.hooksPath', where, cwd=w)
                    if hook and path: p = os.path.join(w, path, hook); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').write('#!/bin/sh\necho "$0 $@" >>"$HEARD"; cat >>"$HEARD" </dev/null\n'); os.chmod(p, mode)
                    r = git(*cmd, cwd=w, exe=exe); got.append((r, take(d + '/heard'), git('ls-files', '-s', cwd=w), git('for-each-ref', cwd=w))); used = take(hand)
                    for x in ('abs', 'tilde'): shutil.rmtree(d + '/' + x, ignore_errors=True)
                mine = {'add': 'post-index-change', 'write-tree': 'post-index-change', 'read-tree': 'post-index-change', 'update-ref': 'reference-transaction'}[cmd[0]]
                if got[0] != got[1]: bad += 1; print('DIFF', where, hook, oct(mode), cmd, got)
                elif used and not (path and hook == mine): bad += 1; print('DIFF handed over without need', where, hook, cmd)
print(f'same: {n} hook cases, {bad} differences'); shutil.rmtree(d)
