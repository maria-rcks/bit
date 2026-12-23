"""merge where both sides have work: ours against real git on random histories, conflicts of every kind included.
After the merge everything git leaves has to be the same: files with their markers and modes, every stage of the
index, MERGE_HEAD, MERGE_MSG, MERGE_MODE, AUTO_MERGE, ORIG_HEAD, refs, reflogs, the merge commit, words, exit status.
Then both go on, with --abort, --continue or a commit, and are compared again.
SPOIL=NAME puts an altered git in our place. The test has to find each of them, or it proves nothing."""
import collections, concurrent.futures as cf, os, random, shutil, subprocess, sys, tempfile
home = os.path.expanduser('~'); R = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/dist/git'); d = tempfile.mkdtemp(prefix='mb-', dir='/dev/shm')
base = {'PATH': os.environ['PATH'], 'HOME': d, 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_EDITOR': 'true', 'BLOOD_GIT_ORIGINAL': os.path.dirname(os.path.abspath(__file__)) + '/original.sh', **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'), ('DATE', '1700000000 +0000'))}}
# What an altered git does after a merge: each changes one thing a user could stumble over. `merge.renames=false` is
# none of them: `ort` takes no notice of it.
SPOILS = {'style': '"$G" -c merge.conflictStyle=diff3 "$@"; exit $?', 'head': '"$G" "$@"; s=$?; rm -f .git/MERGE_HEAD; exit $s', 'message': '"$G" "$@"; s=$?; [ -f .git/MERGE_MSG ] && sed -i /Conflicts/d .git/MERGE_MSG; exit $s',
          'mode': '"$G" "$@"; s=$?; [ -f .git/MERGE_MODE ] && echo no-ff > .git/MERGE_MODE; exit $s', 'auto': '"$G" "$@"; s=$?; rm -f .git/AUTO_MERGE; exit $s', 'stages': '"$G" "$@"; s=$?; [ "$1" = merge ] && [ $s = 1 ] && "$G" add -u; exit $s',
          'renames': 'if [ "$1" = merge ]; then case "$2" in --a*|--c*|--q*) ;; *) shift; set -- merge -X find-renames=100% "$@";; esac; fi; "$G" "$@"; exit $?', 'folders': '"$G" -c merge.directoryRenames=false "$@"; exit $?', 'status': '"$G" "$@"; s=$?; [ "$1" = merge ] && [ $s = 1 ] && s=2; exit $s', 'orig': '"$G" "$@"; s=$?; rm -f .git/ORIG_HEAD; exit $s'}
if os.environ.get('SPOIL'): O = d + '/spoiled'; open(O, 'w').write(f'#!/bin/sh\nG={R}\n' + SPOILS[os.environ['SPOIL']] + '\n'); os.chmod(O, 0o755)
def run(exe, *a, cwd, env={}): r = subprocess.run([exe, *a], cwd=cwd, env={**base, **env}, capture_output=True, stdin=subprocess.DEVNULL); return r.returncode, r.stdout, r.stderr
STATE = ('HEAD', 'ORIG_HEAD', 'MERGE_HEAD', 'MERGE_MSG', 'MERGE_MODE', 'MERGE_AUTOSTASH', 'AUTO_MERGE', 'MERGE_RR', 'SQUASH_MSG', 'COMMIT_EDITMSG', 'config', 'packed-refs')
def shape(g):
    out = {'refs': run(R, 'for-each-ref', cwd=g), 'stages': run(R, 'ls-files', '-s', '-v', '-z', cwd=g)[1].split(b'\0'), 'status': run(R, 'status', '--porcelain=v2', '-z', '--ignored', cwd=g)[1].split(b'\0'), 'commit': run(R, 'cat-file', 'commit', 'HEAD', cwd=g)[1], 'tree': run(R, 'ls-tree', '-r', '-t', 'HEAD', cwd=g)[1], 'fsck': run(R, 'fsck', cwd=g)[0]}
    for p, ds, fs in os.walk(g):
        if p == g: ds.remove('.git')
        for x in ds + fs: q = f'{p}/{x}'; s = os.lstat(q); out[q[len(g):]] = (oct(s.st_mode), os.readlink(q) if os.path.islink(q) else open(q, 'rb').read() if os.path.isfile(q) else '')
    for f in STATE:
        if os.path.exists(f'{g}/.git/{f}'): out[f] = open(f'{g}/.git/{f}', 'rb').read()
    for p, ds, fs in os.walk(g + '/.git'):
        for f in fs:
            if '/logs' in p or f.endswith('.lock'): out[os.path.join(p, f)[len(g):]] = open(os.path.join(p, f), 'rb').read()
    # The tree with the markers in it has to exist, not only its name.
    if 'AUTO_MERGE' in out: out['auto tree'] = run(R, 'ls-tree', '-r', out['AUTO_MERGE'].decode().strip(), cwd=g)
    return out
NAMES = ['a', 'b c', 'd/e', 'd/f', 'd/g/h', 'd/g/i', 'é', 'run', 'x.bat', 'z/y/x', 'd', 'z', 'lib/one', 'lib/two', 'lib/sub/three']
LINES = [b'line %d\n' % k for k in range(40)]
def content(r): return r.choice([b'', b'one\n', b''.join(LINES), b''.join(LINES[:12]), b'bin\0%d' % r.randint(0, 3), b'cr\r\nlf\r\n' * 6, b'no end', b''.join(r.sample(LINES, 20))])
def edit(r, g, k):
    for _ in range(k):
        p = f'{g}/{r.choice(NAMES)}'; x = r.random()
        try:
            # A whole folder gets another name, or a folder a new file: together that asks where the file belongs.
            if r.random() < .16:
                q = r.choice(['lib', 'd', 'lib/sub', 'z'])
                if r.random() < .5: os.path.isdir(f'{g}/{q}') and not os.path.lexists(f'{g}/{q}2') and os.rename(f'{g}/{q}', f'{g}/{q}2')
                elif os.path.isdir(f'{g}/{q}'): open(f'{g}/{q}/added{r.randint(0, 2)}', 'wb').write(content(r))
            elif x < .5 and os.path.isfile(p) and not os.path.islink(p):
                l = open(p, 'rb').read().splitlines(True)
                for _ in range(r.choice([1, 1, 2, 5])): i = r.randint(0, len(l)); l[i:i + r.randint(0, 2)] = [b'changed %d\n' % r.randint(0, 6)] * r.randint(0, 2)
                open(p, 'wb').write(b''.join(l))
            elif x < .62: os.makedirs(os.path.dirname(p), exist_ok=True); os.path.isdir(p) and shutil.rmtree(p); open(p, 'wb').write(content(r))
            elif x < .74: shutil.rmtree(p) if os.path.isdir(p) and not os.path.islink(p) else os.unlink(p)
            elif x < .79: os.path.isfile(p) and os.chmod(p, os.stat(p).st_mode ^ 0o111)
            elif x < .82: os.path.lexists(p) or os.symlink(r.choice(['a', 'nowhere']), p)
            else:
                q = f'{g}/{r.choice(NAMES + ["new", "moved/x", "lib2", "e"])}'
                if not os.path.lexists(q): os.makedirs(os.path.dirname(q), exist_ok=True); os.rename(p, q)
        except OSError: pass
def case(seed):
    r = random.Random(seed); w = f'{d}/{seed}'; m = w + '/m'; os.makedirs(m); bad = []; n = collections.Counter(); git = lambda *a: run(R, *a, cwd=m); git('init', '-q', '-b', 'main')
    save = lambda t: (git('add', '-A'), git('commit', '-qm', t, '--allow-empty'))
    if r.random() < .12: open(m + '/.gitattributes', 'w').write(r.choice(['* text=auto eol=lf\n', '*.bat text eol=crlf\n', 'a merge=union\n', 'a -merge\n', 'a filter=no\n', 'b* conflict-marker-size=9\n']))
    for f in r.sample(NAMES[:9] + NAMES[12:], r.randint(4, 12)): os.makedirs(os.path.dirname(f'{m}/{f}'), exist_ok=True); open(f'{m}/{f}', 'wb').write(content(r))
    save('base')
    if r.random() < .15: git('config', *r.choice([('merge.conflictStyle', 'diff3'), ('merge.conflictStyle', 'zdiff3'), ('merge.renames', 'false'), ('merge.directoryRenames', 'true'), ('merge.log', 'true'), ('diff.renames', 'copies'), ('merge.stat', 'false'), ('core.abbrev', '9'), ('commit.cleanup', 'scissors'), ('rerere.enabled', 'true')]))
    git('switch', '-qc', 'far')
    for k in range(r.randint(1, 3)): edit(r, m, r.randint(1, 3)); save(f'far {k}')
    git('switch', '-q', 'main')
    for k in range(r.randint(1, 2)): edit(r, m, r.randint(1, 3)); save(f'near {k}')
    # Sides that merged each other before have more than one base.
    if r.random() < .15: git('branch', 'old'); git('merge', '-q', '-X', 'ours', 'far'); git('commit', '-qam', 'settled'); git('switch', '-q', 'far'); git('merge', '-q', '-X', 'theirs', 'old'); git('commit', '-qam', 'settled too'); edit(r, m, 1); save('later'); git('switch', '-q', 'main'); edit(r, m, 1); save('later here')
    git('tag', '-am', 'x', 'note', 'far'); git('branch', 'other', 'far~1')
    for step in range(3):
        git('checkout', '-qf', 'main'); git('clean', '-fdqx')
        if r.random() < .25: edit(r, m, 1); r.random() < .2 and git('add', '-A')
        a = r.choice([[]] * 8 + [['-q'], ['--no-ff'], ['--no-commit'], ['--no-stat'], ['-m', 'own words'], ['--squash'], ['-X', 'ours'], ['-X', 'theirs'], ['--no-edit'], ['--log']]) + [r.choice(['far'] * 6 + ['note', 'other', 'far~1', 'FETCH_HEAD'])]
        far = git('rev-parse', 'far')[1].decode().strip(); open(m + '/.git/FETCH_HEAD', 'w').write(f"{far}\t\tbranch 'far' of ../there\n")
        then = r.choice([['merge', '--abort'], ['merge', '--continue'], ['commit', '-qam', 'done'], ['commit', '--no-edit'], ['status'], ['reset', '-q', '--hard'], ['merge', '--quit'], ['checkout', '--ours', '.'], ['merge', 'other']]); got = []; words = []
        for exe, k in ((R, 'r'), (O, 'o')):
            t = f'{w}/{k}'; shutil.rmtree(t, ignore_errors=True); shutil.copytree(m, t, symlinks=True); run(R, 'update-index', '-q', '--refresh', cwd=t); open(w + '/hand', 'w').close(); e = {'HANDOFF': w + '/hand'}
            one = run(exe, 'merge', *a, cwd=t, env=e); ours = not any(l.split()[:1] == ['merge'] for l in open(w + '/hand')); s1 = shape(t); r.random() if 0 else None
            if then[0] == 'commit' and 'a' in then[1] or then == ['merge', '--continue']: run(R, 'add', '-A', cwd=t)
            two = run(exe, *then, cwd=t, env=e); got.append((one, s1, two, shape(t)))
        x, y = got; hit = b'CONFLICT' in x[0][1]; n['merges'] += 1; n['conflicts'] += hit; n['clean'] += b'Merge made' in x[0][1]; n['conflicts ours'] += hit and ours; n['clean ours'] += b'Merge made' in x[0][1] and ours
        for kind in ('content', 'add/add', 'modify/delete', 'rename/delete', 'rename/add', 'rename/rename', 'file/directory', 'directory rename', 'binary', 'distinct types', 'file location'): n[kind] += ('CONFLICT (' + kind).encode() in x[0][1]
        for part, i, j in (('after the merge', 0, 1), ('after ' + ' '.join(then), 2, 3)):
            if x[i] != y[i] or x[j] != y[j]: bad.append(f'DIFF seed {seed} step {step} merge {a} {part}: said {x[i]} / {y[i]} | ' + str([(k, x[j].get(k), y[j].get(k)) for k in {**x[j], **y[j]} if x[j].get(k) != y[j].get(k)][:3])[:900]); break
    shutil.rmtree(w); return n, bad
if __name__ == '__main__':
    with cf.ProcessPoolExecutor(16) as pool: got = list(pool.map(case, range(int(sys.argv[1]) if sys.argv[1:] else 300)))
    bad = [b for _, x in got for b in x]; t = sum((n for n, _ in got), collections.Counter())
    print('\n'.join(sorted(bad, key=len)[:int(os.environ.get('SHOW', 6))])); print('kinds:', {k: v for k, v in t.items() if k not in ('merges', 'conflicts', 'clean', 'conflicts ours', 'clean ours')})
    print(f"same: {t['merges']} merges, {len(bad)} differences; ours: {t['clean ours']} of {t['clean']} clean ones, {t['conflicts ours']} of {t['conflicts']} with conflicts"); subprocess.run(['rm', '-r', d])
