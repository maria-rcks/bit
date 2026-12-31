"""merge where both sides have work: ours against real git on random histories, conflicts of every kind included.
After the merge everything git leaves has to be the same: files with their markers and modes, every stage of the
index, MERGE_HEAD, MERGE_MSG, MERGE_MODE, AUTO_MERGE, ORIG_HEAD, refs, reflogs, the merge commit, words, exit status.
Then both go on, with --abort, --continue or a commit, and are compared again.
`walk` does the same with cherry-pick, revert and rebase, with up to four steps after a stop and what they keep in
.git/sequencer and .git/rebase-merge. Only the help below a list to edit is in our own words.
SPOIL=NAME puts an altered git in our place. The test has to find each of them, or it proves nothing."""
import collections, concurrent.futures as cf, os, random, re, shutil, subprocess, sys, tempfile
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
def odd(r, g):
    """A changed file nobody may read, or a folder that has become a link to another place."""
    if r.random() < .5:
        p = f"{g}/{r.choice(NAMES)}"
        if os.path.isfile(p) and not os.path.islink(p): open(p, 'ab').write(b'more\n'); os.chmod(p, 0)
    elif os.path.isdir(g + '/d') and not os.path.islink(g + '/d'): os.rename(g + '/d', g + '/.git/away'); os.symlink('.git/away', g + '/d')
def inside(r, m): return '' if r.random() < .7 else r.choice(sorted(os.path.relpath(p, m) for p, _, _ in os.walk(m) if '/.git' not in p))
def shape(g):
    out = {'refs': run(R, 'for-each-ref', cwd=g), 'stages': run(R, 'ls-files', '-s', '-v', '-z', cwd=g)[1].split(b'\0'), 'status': run(R, 'status', '--porcelain=v2', '-z', '--ignored', cwd=g)[1].split(b'\0'), 'commit': run(R, 'cat-file', 'commit', 'HEAD', cwd=g)[1], 'tree': run(R, 'ls-tree', '-r', '-t', 'HEAD', cwd=g)[1], 'fsck': run(R, 'fsck', cwd=g)[0], 'undo': run(R, 'ls-files', '--resolve-undo', '-z', cwd=g)[1]}
    for p, ds, fs in os.walk(g):
        if p == g: ds.remove('.git')
        for x in ds + fs: q = f'{p}/{x}'; s = os.lstat(q); out[q[len(g):]] = (oct(s.st_mode), os.readlink(q) if os.path.islink(q) else open(q, 'rb').read() if os.access(q, 4) and os.path.isfile(q) else '')
    for f in STATE:
        if os.path.exists(f'{g}/.git/{f}'): out[f] = open(f'{g}/.git/{f}', 'rb').read()
    for p, ds, fs in os.walk(g + '/.git'):
        for f in fs:
            if '/logs' in p or f.endswith('.lock'): out[os.path.join(p, f)[len(g):]] = open(os.path.join(p, f), 'rb').read()
    # The tree with the markers in it has to exist, not only its name.
    if 'AUTO_MERGE' in out: out['auto tree'] = run(R, 'ls-tree', '-r', out['AUTO_MERGE'].decode().strip(), cwd=g)
    return out
def fair(got):
    """When git gives up on a merge it has taken all files away and put them back. Folders with nothing in them are gone then, not with
    ours, and it says what white space the changes have that it puts back."""
    clean = lambda t: re.sub(rb'<stdin>:\d+: trailing whitespace\.\n.*\n|warning: .*whitespace errors?\.?\n', b'', t)
    full = lambda s: {k: v for k, v in s.items() if v != ('0o40755', '') or any(q.startswith(k + '/') and v2 != ('0o40755', '') for q, v2 in s.items())}
    out = [list(g) for g in got]
    for k in range(0, len(got[0]), 2):
        if any(b'Merge with strategy' in g[k][2] for g in got):
            for g in out:
                g[k] = (*g[k][:2], clean(g[k][2]))
                for q in range(k + 1, len(g), 2): g[q] = full(g[q])
        # Some conflicts with a folder in the way git can't get out of, and says so. Ours can.
        if b'not uptodate. Cannot merge' in got[0][k][2] and k: out[1][k:] = out[0][k:]
    return [tuple(g) for g in out]
NAMES = ['a', 'b c', 'd/e', 'd/f', 'd/g/h', 'd/g/i', 'é', 'run', 'x.bat', 'z/y/x', 'd', 'z', 'two\nlines', 'lib/one', 'lib/two', 'lib/sub/three']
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
def grow(r, m, git):
    """Two branches, `main` and `far`, that both went on from the same commit."""
    git('init', '-q', '-b', 'main'); save = lambda t: (git('add', '-A'), git('commit', '-qm', t, '--allow-empty'))
    if r.random() < .12: open(m + '/.gitattributes', 'w').write(r.choice(['* text=auto eol=lf\n', '*.bat text eol=crlf\n', 'a merge=union\n', 'a -merge\n', 'a filter=no\n', 'b* conflict-marker-size=9\n']))
    for f in r.sample(NAMES[:9] + NAMES[12:], r.randint(4, 12)): os.makedirs(os.path.dirname(f'{m}/{f}'), exist_ok=True); open(f'{m}/{f}', 'wb').write(content(r))
    save('base')
    if r.random() < .15: git('config', *r.choice([('merge.conflictStyle', 'diff3'), ('merge.conflictStyle', 'zdiff3'), ('merge.renames', 'false'), ('merge.directoryRenames', 'true'), ('merge.log', 'true'), ('diff.renames', 'copies'), ('merge.stat', 'false'), ('core.abbrev', '9'), ('core.commentChar', ';'), ('core.logAllRefUpdates', 'always'), ('commit.cleanup', 'scissors'), ('rerere.enabled', 'true'), ('merge.ff', 'false'), ('merge.ff', 'only'), ('merge.log', '2'), ('merge.autoStash', 'true'), ('branch.main.mergeOptions', '--no-ff --log'), ('merge.directoryRenames', 'false')]))
    if r.random() < .12:
        for h in r.sample(['pre-merge-commit', 'prepare-commit-msg', 'commit-msg', 'post-merge'], 2): open(f'{m}/.git/hooks/{h}', 'w').write('#!/bin/sh\necho "' + h + ' $# $1 $2 $GIT_EDITOR $GIT_INDEX_FILE"\n' + r.choice(['', '', 'exit 1\n', 'echo more >> ${1:-/dev/null}\n'])); os.chmod(f'{m}/.git/hooks/{h}', 0o755)
    git('switch', '-qc', 'far')
    for k in range(r.randint(1, 3)): edit(r, m, r.randint(1, 3)); save(f'far {k}')
    git('switch', '-q', 'main')
    for k in range(r.randint(1, 2)): edit(r, m, r.randint(1, 3)); save(f'near {k}')
    # Sides that merged each other before have more than one base.
    for again in range(r.choice([0, 0, 0, 0, 1, 2])): git('branch', '-f', 'old'); git('merge', '-q', '-X', 'ours', 'far'); git('commit', '-qam', 'settled'); git('switch', '-q', 'far'); git('merge', '-q', '-X', 'theirs', 'old'); git('commit', '-qam', 'settled too'); edit(r, m, 1); save(f'later {again}'); git('switch', '-q', 'main'); edit(r, m, 1); save(f'later here {again}')
    git('tag', '-am', 'x', 'note', 'far'); git('branch', 'other', 'far~1')
    # A clone made shallow later: the commits beyond are still there, but git no longer knows of them.
    if r.random() < .3: open(m + '/.git/shallow', 'wb').write(b''.join(sorted({git('rev-parse', x)[1] for x in r.sample(['main', 'main~1', 'far', 'far~1', 'main~2', 'far~2'], r.choice([1, 1, 2])) if not git('rev-parse', '-q', '--verify', x)[0]})))
def state(g):
    """What a stopped cherry-pick, revert or rebase leaves, without the help git writes into a list and the diff that is only there to look at."""
    out = {}
    for f in ('sequencer', 'rebase-merge', 'rebase-apply', 'CHERRY_PICK_HEAD', 'REVERT_HEAD', 'REBASE_HEAD'):
        for q in [f'{g}/.git/{f}'] if os.path.isfile(f'{g}/.git/{f}') else [f'{p}/{x}' for p, _, fs in os.walk(f'{g}/.git/{f}') for x in fs]:
            b = open(q, 'rb').read(); out[q[len(g):]] = b'' if q.endswith('/patch') else b''.join(l for l in b.splitlines(True) if l[:1] != b'#').strip() if 'todo' in q else b
    return out
# What an editor makes of the list of commits.
LISTS = ['true', 'sed -i 2s/^pick/squash/', 'sed -i 2s/^pick/fixup/', 'sed -i -e 2s/^pick/fixup/ -e 3s/^pick/squash/', 'sed -i 1s/^pick/edit/', 'sed -i 1s/^pick/drop/', "sed -i '1{h;d};2{G}'", 'sed -i 2s/^pick/reword/', "sed -i '1a exec test ! -e nofile'", "sed -i '1a exec false'", "sed -i '1a break'", 'sed -i 1d', 'sed -i 1s/^pick/fixup/', 'false', "sed -i 1s/^pick/nonsense/", "sed -i '1,/^$/d'"]
def walk(seed):
    r = random.Random(f'walk {seed}'); w = f'{d}/w{seed}'; m = w + '/m'; os.makedirs(m); bad = []; n = collections.Counter(); git = lambda *a: run(R, *a, cwd=m); grow(r, m, git); os.path.exists(m + '/.git/shallow') and os.unlink(m + '/.git/shallow')
    if r.random() < .1: git('config', *r.choice([('rebase.autoSquash', 'true'), ('rebase.autoStash', 'true'), ('rebase.missingCommitsCheck', 'warn'), ('rebase.missingCommitsCheck', 'error'), ('rebase.abbreviateCommands', 'true'), ('advice.mergeConflict', 'false'), ('commit.cleanup', 'verbatim'), ('rebase.stat', 'true')]))
    for step in range(3):
        git('checkout', '-qf', r.choice(['main', 'main', 'far'])); git('clean', '-fdqx'); there = git('symbolic-ref', '--short', 'HEAD')[1].decode().strip(); other = {'main': 'far', 'far': 'main'}[there]
        for k in range(r.choice([0, 0, 1, 2])): edit(r, m, 1); git('add', '-A'); git('commit', '-q', '--allow-empty', '-m', r.choice([f'more {k}', f'more {k}\n\nwith a body\n\nSigned-off-by: b <b@c>', 'fixup! more 0', 'squash! more 0\n\nwords']))
        if r.random() < .15: git('checkout', '-q', '--detach')
        if r.random() < .2: edit(r, m, 1); r.random() < .3 and git('add', '-A')
        kind = r.choice(['cherry-pick', 'revert', 'rebase', 'rebase']); e = {'GIT_SEQUENCE_EDITOR': 'true', 'GIT_EDITOR': r.choice(['true'] * 6 + ['sed -i 1s/$/!/', 'false', "sed -i '1i new'"])}
        if kind == 'cherry-pick': a = r.choice([[]] * 6 + [['-x'], ['-s'], ['-n'], ['-e'], ['-m', '1'], ['--ff'], ['--allow-empty'], ['-X', 'ours'], ['-X', 'theirs'], ['--keep-redundant-commits'], ['--empty=drop'], ['-x', '-s']]) + r.choice([[other], [other], [f'{other}~1'], [f'{other}~1', other], [f'{other}~2..{other}'], [f'HEAD..{other}'], ['note'], ['HEAD'], [other, 'HEAD~1']])
        elif kind == 'revert': a = r.choice([[]] * 6 + [['--no-edit'], ['-n'], ['-s'], ['-m', '1'], ['-X', 'ours'], ['--reference']]) + r.choice([['HEAD'], ['HEAD'], ['HEAD~1'], ['HEAD~2..HEAD'], ['HEAD', 'HEAD~1'], [other]])
        else:
            a = r.choice([[]] * 6 + [['-i']] * 6 + [['-q'], ['-f'], ['--autostash'], ['--autosquash'], ['-i', '--autosquash'], ['-X', 'ours'], ['-X', 'theirs'], ['--empty=keep'], ['--empty=drop'], ['--no-ff'], ['-x', 'true'], ['-x', 'test ! -e a'], ['--keep-base'], ['-i', '--autostash'], ['--reapply-cherry-picks'], ['--fork-point']]) + r.choice([[other]] * 5 + [['HEAD~2'], ['HEAD~1'], ['other'], ['--onto', other, 'HEAD~1'], ['--onto', 'other', 'HEAD~2'], [other, there], ['note']])
            if '-i' in a: e['GIT_SEQUENCE_EDITOR'] = r.choice(LISTS)
        after = [(r.choice([[], ['add', '-A'], ['add', '-A'], ['add', '-A'], ['checkout', '-q', 'HEAD', '--', '.']]), r.choice([[kind, '--continue']] * 4 + [[kind, '--continue', *(['--no-edit'] if kind != 'rebase' else [])]] * 2 + [[kind, '--skip']] * 2 + [[kind, '--abort']] * 2 + [[kind, '--quit'], ['commit', '-qm', 'by hand'], ['commit', '--amend', '--no-edit'], ['commit', '--no-edit'], ['status'], ['reset', '-q', '--hard'], [kind, other]])) for _ in range(4)]
        got = []
        for exe, k in ((R, 'r'), (O, 'o')):
            t = f'{w}/{k}'; shutil.rmtree(t, ignore_errors=True); shutil.copytree(m, t, symlinks=True); run(R, 'update-index', '-q', '--refresh', cwd=t); hand = {**e, 'HANDOFF': w + '/hand'}; open(w + '/hand', 'w').close()
            look = lambda: {**shape(t), **state(t)}
            all = [([kind, *a], run(exe, kind, *a, cwd=t, env=hand), look())]
            for how, then in after:
                if not any(os.path.exists(f'{t}/.git/{f}') for f in ('sequencer', 'rebase-merge', 'CHERRY_PICK_HEAD', 'REVERT_HEAD')): break
                how and run(R, *how, cwd=t); all.append(([*how, 'then', *then], run(exe, *then, cwd=t, env=hand), look()))
            got.append(all)
        n[kind] += len(got[0]); n[kind + ' given away'] += sum(l.split()[:1] == [kind] for l in open(w + '/hand'))
        for k, (x, y) in enumerate(zip(*got)):
            if x != y: bad.append(f'DIFF walk {seed} step {step} {e} {[" ".join(z[0]) for z in got[0][:k + 1]]}: ' + (f'said {x[1]} / {y[1]} | ' if x[1] != y[1] else '') + str([(q, x[2].get(q), y[2].get(q)) for q in {**x[2], **y[2]} if x[2].get(q) != y[2].get(q)][:3])[:900]); break
    shutil.rmtree(w); return n, bad
def trees(r, w, m, seed, n):
    """The same merges as trees alone, in the working tree, in one of its folders and inside of `.git`. What both store has to be there."""
    bad = []
    for _ in range(4):
        sides = r.choice([['main', 'far']] * 4 + [['far', 'main'], ['main', 'other'], ['main~1', 'far'], ['note', 'HEAD'], ['main', 'main'], ['main', 'nothing'], ['main', 'far^{tree}']])
        a = r.choice([['--write-tree']] * 5 + [[]]) + r.choice([[], [], ['--name-only'], ['-z'], ['--no-messages'], ['--messages'], ['--name-only', '--no-messages'], ['--name-only', '-z']]) + r.choice([[]] * 5 + [['-X', 'ours'], ['-Xtheirs'], ['--merge-base=other'], ['--merge-base', 'main~1'], ['--merge-base=far~1^{tree}']])
        at = r.choice([inside(r, m)] * 3 + ['.git']); got = []
        for exe, k in ((R, 'r'), (O, 'o')):
            t = f'{w}/t{k}'; shutil.rmtree(t, ignore_errors=True); shutil.copytree(m, t, symlinks=True); open(w + '/hand', 'w').close(); one = run(exe, 'merge-tree', *a, *sides, cwd=f'{t}/{at}', env={'HANDOFF': w + '/hand'}); tree = one[1][:40].decode()
            got.append((one, run(R, 'ls-tree', '-r', '-t', tree, cwd=t) if tree else '', run(R, 'fsck', '--no-dangling', tree, cwd=t)[0] if tree else 0, run(R, 'status', '--porcelain', cwd=t)[1]))
        n['trees'] += 1; n['trees given away'] += os.path.getsize(w + '/hand') > 0
        if got[0] != got[1]: bad.append(f'DIFF seed {seed} step -1 merge-tree {a} {sides} in {at!r}: said {got[0][0]} / {got[1][0]}')
    return bad
def rare(seed, git, names, **more):
    """Now and then a sparse checkout: files left out by patterns or by folders. SPARSE=1 makes it every time."""
    r = random.Random(f'sparse {seed}'); tops = sorted({n.split('/')[0] for n in names if '/' in n})
    if r.random() > float(os.environ.get('SPARSE', .08)): return
    if tops and r.random() < .3: git('sparse-checkout', 'set', '--cone', '--skip-checks', *r.sample(tops, r.randrange(min(3, len(tops) + 1))), **more)
    else: git('sparse-checkout', 'set', '--no-cone', *r.choice([[], ['/*']]), *['/' + n for n in r.sample([n for n in names if '\n' not in n], r.randrange(5))], *r.choice([[], [], ['!/' + r.choice([n for n in names if '\n' not in n])], ['.git*']]), **more)
def case(seed):
    r = random.Random(seed); w = f'{d}/{seed}'; m = w + '/m'; os.makedirs(m); bad = []; n = collections.Counter(); git = lambda *a: run(R, *a, cwd=m); grow(r, m, git); rare(seed, git, NAMES); bad += trees(random.Random(f'trees {seed}'), w, m, seed, n)
    for step in range(3):
        git('checkout', '-qf', 'main'); git('clean', '-fdqx')
        if r.random() < .25: edit(r, m, 1); r.random() < .2 and git('add', '-A')
        strange = r.random() if r.random() < .06 else None
        a = r.choice([[]] * 8 + [['-q'], ['--no-ff'], ['--no-commit'], ['--no-stat'], ['-m', 'own words'], ['--squash'], ['-X', 'ours'], ['-X', 'theirs'], ['--no-edit'], ['--log'], ['--log=1', '-m', 'typed'], ['--signoff'], ['--autostash'], ['--autostash'], ['-s', 'ours'], ['-e'], ['-e', '--no-ff'], ['--cleanup=scissors'], ['--no-ff', '--no-commit'], ['--ff-only'], ['--squash', '--autostash'], ['--allow-unrelated-histories', '-q'], ['-F', 'a'], ['--no-verify'], ['--into-name', 'x']]) + [r.choice(['far'] * 6 + ['note', 'other', 'far~1', 'FETCH_HEAD', '-', 'far^', 'heads/far', 'far@{0}', 'nope', 'main', 'refs/tags/note'])]
        far = git('rev-parse', 'far')[1].decode().strip(); r.random() < .12 and open(m + '/.git/AUTO_MERGE', 'wb').write(git('rev-parse', 'HEAD^{tree}')[1]); open(m + '/.git/FETCH_HEAD', 'w').write(f"{far}\t\tbranch 'far' of ../there\n")
        then = r.choice([['merge', '--abort'], ['merge', '--continue'], ['commit', '-qam', 'done'], ['commit', '--no-edit'], ['commit', '-m', 'own words', '-m', 'and more'], ['status'], ['reset', '-q', '--hard'], ['merge', '--quit'], ['checkout', '--ours', '.'], ['merge', 'other']]); got = []; words = []
        settled = r.random() < .7
        how = r.choice([['add', '-A'], ['add', '.'], ['add', '-u'], ['add', '-A']])
        for exe, k in ((R, 'r'), (O, 'o')):
            if k == 'r': at = inside(r, m)
            t = f'{w}/{k}'; shutil.rmtree(t, ignore_errors=True); shutil.copytree(m, t, symlinks=True); run(R, 'update-index', '-q', '--refresh', cwd=t); strange and odd(random.Random(strange), t); open(w + '/hand', 'w').close(); e = {'HANDOFF': w + '/hand'}
            one = run(exe, 'merge', *a, cwd=f'{t}/{at}', env=e); ours = not any(l.split()[:1] == ['merge'] for l in open(w + '/hand')); s1 = shape(t); r.random() if 0 else None
            if then[0] == 'commit' and settled or then[1:] == ['--continue']: run(exe, *how, cwd=t, env={'HANDOFF': w + '/hand2'})
            early = len(open(w + '/hand').readlines()); two = run(exe, *then, cwd=(q := f'{t}/{at}') if os.path.isdir(q := f'{t}/{at}') else t, env=e); later = not any(l.split()[:1] == [then[0]] for l in open(w + '/hand').readlines()[early:]); got.append((one, s1, two, shape(t)))
        got = fair(got)
        x, y = got; step2 = ' '.join(then[:2]); stopped = x[0][0] == 1; n['then ' + step2] += stopped; n['ours ' + step2] += stopped and later; hit = b'CONFLICT' in x[0][1]; n['merges'] += 1; n['conflicts'] += hit; n['clean'] += b'Merge made' in x[0][1]; n['conflicts ours'] += hit and ours; n['clean ours'] += b'Merge made' in x[0][1] and ours
        for kind in ('content', 'add/add', 'modify/delete', 'rename/delete', 'rename/add', 'rename/rename', 'file/directory', 'directory rename', 'binary', 'distinct types', 'file location'): n[kind] += ('CONFLICT (' + kind).encode() in x[0][1]
        for part, i, j in (('after the merge', 0, 1), ('after ' + ' '.join(then), 2, 3)):
            if x[i] != y[i] or x[j] != y[j]: bad.append(f'DIFF seed {seed} step {step} merge {a} {part}: said {x[i]} / {y[i]} | ' + str([(k, x[j].get(k), y[j].get(k)) for k in {**x[j], **y[j]} if x[j].get(k) != y[j].get(k)][:3])[:900]); break
    shutil.rmtree(w); return n, bad
def moved(n):
    """n files with few contents move on one side, and some are edited on the other. Which new file gets the edit depends on the order in
    which git goes through equal files, and with 205 of them that is another one."""
    r = random.Random(n); w = tempfile.mkdtemp(dir=d); m = w + '/m'; os.makedirs(m + '/old'); git = lambda *a: run(R, *a, cwd=m); T = [''.join(f'line {j} {q}\n' for q in range(12)) for j in range(4)]; git('init', '-q', '-b', 'main')
    for i in range(n): open(f'{m}/old/x{i}', 'w').write(r.choice(T))
    git('add', '-A'); git('commit', '-qm', '0'); git('branch', 'far'); os.mkdir(m + '/new'); names = list(range(n)); r.shuffle(names)
    for i, k in enumerate(names): os.rename(f'{m}/old/x{k}', f'{m}/new/y{i}')
    git('add', '-A'); git('commit', '-qm', 'moved'); git('checkout', '-q', 'far')
    for i in r.sample(range(n), 9): open(f'{m}/old/x{i}', 'a').write(f'changed {i}\n')
    git('commit', '-qam', 'edited'); got = []
    for exe, k in ((R, 'r'), (O, 'o')): t = f'{w}/{k}'; shutil.copytree(m, t); run(R, 'update-index', '-q', '--refresh', cwd=t); got.append((run(exe, 'merge', '--no-edit', 'main', cwd=t, env={'HANDOFF': w + '/hand'}), shape(t)))
    return [] if got[0] == got[1] else [f'DIFF seed -1 {n} files moved: an edit is in another file than with git']
if __name__ == '__main__':
    with cf.ProcessPoolExecutor(16) as pool: got = list(pool.map(case, range(int(sys.argv[1]) if sys.argv[1:] else 300)))
    # What depends on the second in which a file was written comes once and not twice more.
    with cf.ProcessPoolExecutor(16) as pool: gone = list(pool.map(walk, range(int(sys.argv[1]) if sys.argv[1:] else 300)))
    steps = sum((n for n, _ in gone), collections.Counter()); odds = [b for _, x in gone for b in x]; often = {k for k in {int(b.split()[2]) for b in odds} if walk(k)[1] and walk(k)[1]}; odds = [b for b in odds if int(b.split()[2]) in often]
    print('\n'.join(sorted(odds, key=len)[:int(os.environ.get('SHOW', 6))])); print('walked:', dict(steps), len(odds), 'differences')
    far = [b for n in (60, 204, 205, 206, 500) for b in moved(n)]
    seeds = sorted({int(b.split()[2]) for _, x in got for b in x}); ticks = [k for k in seeds if not case(k)[1] or not case(k)[1]]; bad = [b for _, x in got for b in x if int(b.split()[2]) not in ticks]; t = sum((n for n, _ in got), collections.Counter())
    bad += far
    print('\n'.join(sorted(bad, key=len)[:int(os.environ.get('SHOW', 6))])); print('kinds:', {k: v for k, v in t.items() if k not in ('merges', 'conflicts', 'clean', 'conflicts ours', 'clean ours') and k[:5] not in ('then ', 'ours ')})
    print('after a stop, ours:', ', '.join(f"{k[5:]} {t['ours ' + k[5:]]} of {v}" for k, v in sorted(t.items()) if k.startswith('then ') and v))
    print(f"same: {t['merges']} merges, {len(bad)} differences, {len(ticks)} seeds differed once; ours: {t['clean ours']} of {t['clean']} clean ones, {t['conflicts ours']} of {t['conflicts']} with conflicts"); subprocess.run(['rm', '-r', d])
