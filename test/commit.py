"""commit: ours against real git on random repositories, then hooks, signing, templates and editors."""
import collections, concurrent.futures as cf, os, random, shutil, subprocess, sys, tempfile, time
home = os.path.expanduser('~'); R = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/dist/git')
d = tempfile.mkdtemp(prefix='co-', dir='/dev/shm'); hand = d + '/handoff'; open(hand, 'w').close()
base = {'PATH': os.environ['PATH'], 'HOME': d, 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_ORIGINAL': os.path.dirname(os.path.abspath(__file__)) + '/original.sh', 'HANDOFF': hand, 'GIT_EDITOR': 'false',
        'GIT_AUTHOR_NAME': 'A U Thor', 'GIT_AUTHOR_EMAIL': 'a@b', 'GIT_AUTHOR_DATE': '1700000000 +0100', 'GIT_COMMITTER_NAME': 'C O', 'GIT_COMMITTER_EMAIL': 'c@d', 'GIT_COMMITTER_DATE': '1700000001 -0930'}
# FRONT=1 runs every command as a program does: from elsewhere, with `-C` and settings in front.
FRONT = ['-c', 'core.fsync=objects,reference', '-c', 'core.fsyncMethod=fsync', '-c', 'core.fsmonitor=false', '-c', 'sparse.expectFilesOutsideOfPatterns=false'] if os.environ.get('FRONT') else []
def git(*a, cwd, exe=R, env={}, inp=b''): r = subprocess.run([exe, *(["-C", cwd, *FRONT] if FRONT else []), *a], cwd="/" if FRONT else cwd, env={k: v for k, v in {**base, **env}.items() if v is not None}, input=inp, capture_output=True); return r.returncode, r.stdout, r.stderr
def read(p): return open(p, 'rb').read() if os.path.exists(p) else None
def entries(g, index='index'):
    p = f'{g}/.git/{index}'; out = []
    if not os.path.exists(p): return out
    b = open(p, 'rb').read(); at = 12
    for _ in range(int.from_bytes(b[8:12], 'big')):
        w = [int.from_bytes(b[at + 4 * i:at + 4 * i + 4], 'big') for i in range(10)]; x = 2 if b[at + 60] & 0x40 else 0; end = b.index(b'\0', at + 62 + x); name = b[at + 62 + x:end]
        try: st = os.lstat(os.path.join(g.encode(), name)); own = [w[0] == st.st_ctime_ns // 10**9, w[1] == st.st_ctime_ns % 10**9, w[5] == st.st_ino & 0xFFFFFFFF]
        except OSError: own = ['no file', w[0] == 0]
        out.append((name, own, w[2:4], w[6:], b[at + 40:at + 60].hex(), b[at + 60:at + 62 + x].hex())); at += (end - at + 8) // 8 * 8
    i = b.rfind(b'TREE'); return out + [('TREE', b[i:-20] if i > 0 else b'')]
def shape(g):
    logs = {os.path.join(p, f)[len(g):]: read(os.path.join(p, f)) for p, _, fs in os.walk(g + '/.git/logs') for f in fs}
    return {'index': entries(g), 'refs': git('for-each-ref', cwd=g)[1], 'HEAD': os.path.islink(g + '/.git/HEAD') or read(g + '/.git/HEAD'), 'logs': logs, 'message': read(g + '/.git/COMMIT_EDITMSG'), 'commit': git('cat-file', 'commit', 'HEAD', cwd=g), 'status': git('status', '--porcelain', cwd=g), 'heard': read(g + '/.git/heard'),
            'fsck': [l for l in git('fsck', '--strict', cwd=g)[1].splitlines() if not l.startswith((b'dangling', b'notice'))], 'left': sorted(''.join(c for c in f if not c.isdigit()) for p, _, fs in os.walk(g + '/.git') for f in fs if 'lock' in f or f.startswith('next-index'))}
def tell(label, x, y, s, t):
    out = [label]
    if x != y: out.append(f'said {x} / {y}')
    for k in s:
        if s[k] != t[k]: out.append(f'{k}: ' + (f'{[e for e in s[k] if e not in t[k]][:2]} / {[e for e in t[k] if e not in s[k]][:2]}' if isinstance(s[k], list) else f'{s[k]} / {t[k]}'))
    return ' | '.join(out)[:900]
NAMES = ['a', 'b', 'c.txt', 's/a', 's/b', 's/t/x', 'é', 'z z', 'run']
def edit(r, g, n):
    for _ in range(n):
        p = f'{g}/{r.choice(NAMES)}'; x = r.random()
        try:
            if x < .6: os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(r.choice([b'', b'one\n', b'two\ntwo\n', b'a\nb\nc\nd\ne\nf\ng\n', b'a\nb\nc\nd\ne\nf\nG\n', b'bin\0', r.randbytes(20)]))
            elif x < .75 and os.path.exists(p): os.unlink(p)
            elif x < .85 and os.path.exists(p): os.chmod(p, os.stat(p).st_mode ^ 0o111)
            elif x < .92 and os.path.exists(p): os.utime(p, (1.6e9 + r.randint(0, 9), 1.6e9 + r.randint(0, 9)))
            elif os.path.exists(p) and not os.path.exists(g + '/moved'): os.rename(p, g + '/moved')
        except OSError: pass
MESSAGES = [['-m', 'plain'], ['-m', '  spaces  \n\n\n\nbody \t \n\n'], ['-m', 'one', '-m', 'two'], ['-m', ''], ['-m', ' \n\t\n'], ['-m', 'Signed-off-by: x <y>'], ['-s', '-m', 's\n\nb\n\nSigned-off-by: x <y>\n--\n2.47.3'], ['-s', '-m', 's\n\nFix: x\nno trailer\nneither'], ['-m', '# not a comment\nx'], ['-m', b'latin \xe9'], ['-m', 'tab\there\x0bvt'], ['-F', 'MSG'], ['-F', '-'], ['--message=long'], ['-m', 'su\nbject\n\nbody'], ['-m', '100% %h %s']]
def options(r):
    m = r.choice(MESSAGES); a = []; x = r.random()
    if r.random() < .03: return m + ['--only', '--allow-empty']
    if x < .2: a = ['--amend'] + r.choice([['--no-edit'], ['--no-edit'], m])
    else: a = list(m)
    a += [o for o, p in (('-q', .4), ('-a', .3), ('--allow-empty', .3), ('--no-verify', .2), ('--allow-empty-message', .1)) if r.random() < p]
    a += [y for o, p in ((['-s'], .08), (['--author=N M <n@m>'], .04), (['--date=2024-01-02 03:04:05 +0100'], .04), (['--date', 'Tue, 2 Jan 2024 03:04:05 -0500'], .02), (['--trailer', 'K: v'], .05), (['--trailer=Signed-off-by=x <y>'], .02), (['--cleanup=' + r.choice(['strip', 'verbatim', 'whitespace'])], .05), (['--dry-run'], .02), (['-v'], .03)) if r.random() < p for y in o]
    if a[0] == '-m' and r.random() < .1: a = r.choice([['-C', 'HEAD'], ['--reuse-message=HEAD~1'], ['--fixup', 'HEAD'], ['--fixup=HEAD~1', '-m', 'more'], ['--squash', 'HEAD', '-m', 'sq'], ['-C', 'HEAD', '--reset-author'], ['-C', 'nope']]) + a[2:]
    if '-a' not in a and r.random() < .05: a += ['-i', r.choice(NAMES)]
    if '-a' not in a and '-i' not in a and r.random() < .25: a += ['--'] * (r.random() < .6) + [r.choice(NAMES + ['s', 's/t', './a', 'moved', 'nothing', '*.txt']) for _ in range(r.randint(1, 2))]
    elif r.random() < .1 and len(a) > 1 and a[0] == '-m': a = ['-qm', a[1]]
    return a
# EDIT=1 leaves the message to an editor. This one shows what it was given.
EDIT = bool(os.environ.get('EDIT')); SHOWS = d + '/shows'
open(SHOWS, 'w').write('#!/bin/sh\nfor f; do echo "for ${f##*/}"; cat "$f"; done; env | grep ^GIT_ | grep -v -e GIT_EXEC_PATH -e GIT_CONFIG | sed "s#$PWD##" | sort\nprintf "typed  \\n\\n\\n# gone\\n  # stays\\nbody\\n" >"$f"\n'); os.chmod(SHOWS, 0o755)
EDITORS = [{'GIT_EDITOR': SHOWS}] * 6 + [{'GIT_EDITOR': e} for e in ('cat', 'true', ':', 'false', 'echo typed >', 'echo "" >>', 'rm', 'exit 3;', '/nonexistent', 'no-such-editor', 'no such editor', '/etc/passwd', 'sleep .3; kill -INT $PPID; echo typed >', 'sleep .3; kill -QUIT $PPID; echo typed >', 'sh -c \'kill -9 $$\'', 'kill -9 $$;', "printf 'nul\\0' >", "printf 'latin \\351' >", SHOWS + ' -x')] + [
    {'GIT_EDITOR': None, 'VISUAL': SHOWS, 'TERM': 'xterm'}, {'GIT_EDITOR': None, 'VISUAL': SHOWS, 'EDITOR': 'false', 'TERM': 'dumb'}, {'GIT_EDITOR': None, 'EDITOR': SHOWS}, {'GIT_EDITOR': None, 'TERM': 'dumb'}, {'GIT_EDITOR': None, 'EDITOR': None, 'VISUAL': None, 'TERM': None}, {'GIT_EDITOR': SHOWS, 'GIT_COMMITTER_NAME': 'A U Thor', 'GIT_COMMITTER_EMAIL': 'a@b'}]
def typing(r, m):
    if r.random() < .2: git('config', *r.choice([('core.editor', 'cat'), ('core.commentChar', ';'), ('commit.template', 'MSG'), ('commit.status', 'false'), ('status.short', 'true'), ('status.showUntrackedFiles', 'no'), ('color.ui', 'always'), ('advice.statusHints', 'false'), ('advice.waitingForEditor', 'false'), ('status.relativePaths', 'false')]), cwd=m)
    if r.random() < .3: git('config', 'branch.main.remote', '.', cwd=m); git('config', 'branch.main.merge', 'refs/heads/side', cwd=m); r.random() < .5 and git('branch', '-f', 'side', r.choice(['HEAD', 'HEAD~']), cwd=m); r.random() < .4 and git('update-ref', 'refs/heads/side', git('commit-tree', 'HEAD^{tree}', '-p', 'HEAD~', '-m', 'far', cwd=m)[1].decode().strip() or 'HEAD', cwd=m)
    return r.choice([[]] * 12 + [['-c', 'HEAD'], ['-m', 'given', '-e'], ['--squash', 'HEAD'], ['-s'], ['-v']]) + [o for o, p in (('-q', .3), ('-a', .4), ('--allow-empty', .3), ('--no-verify', .1), ('--allow-empty-message', .2), ('--amend', .05), ('--no-edit', .03)) if r.random() < p]
CALM = False
def calm():
    """Facts about files count in whole seconds. In a repeat, both copies are made early in the same one."""
    if CALM and time.time() % 1 > .35: time.sleep(1.02 - time.time() % 1)
def again(seed):
    global CALM
    CALM = True
    try: return case(seed)
    finally: CALM = False
def rare(seed, git, names, **more):
    """Now and then a sparse checkout: files left out by patterns or by folders. SPARSE=1 makes it every time."""
    r = random.Random(f'sparse {seed}'); tops = sorted({n.split('/')[0] for n in names if '/' in n})
    if r.random() > float(os.environ.get('SPARSE', .08)): return
    if tops and r.random() < .3: git('sparse-checkout', 'set', '--cone', '--skip-checks', *r.sample(tops, r.randrange(min(3, len(tops) + 1))), **more)
    else: git('sparse-checkout', 'set', '--no-cone', *r.choice([[], ['/*']]), *['/' + n for n in r.sample([n for n in names if '\n' not in n], r.randrange(5))], *r.choice([[], [], ['!/' + r.choice([n for n in names if '\n' not in n])], ['.git*']]), **more)
def case(seed):
    r = random.Random(seed); w = f'{d}/{seed}'; m, g, o = w + '/m', w + '/g', w + '/o'; os.makedirs(m); git('init', '-q', '-b', 'main', cwd=m); open(m + '/.git/info/exclude', 'w').write('MSG\n'); open(m + '/MSG', 'w').write('from a file\n\nbody\n'); out = []
    if r.random() < .15: git('config', *r.choice([('core.logAllRefUpdates', 'always'), ('core.quotepath', 'false'), ('core.fsync', 'all'), ('commit.gpgsign', 'false'), ('diff.renames', 'false'), ('core.abbrev', '12'), ('gc.auto', '0'), ('commit.cleanup', 'verbatim'), ('core.hooksPath', '.none'), ('maintenance.auto', 'false')]), cwd=m)
    if r.random() < .1: open(m + '/.gitattributes', 'w').write(r.choice(['* filter=up\n', '*.txt text eol=crlf\n', '* text=auto\n', 'a binary\n', 's/* filter=up\n'])); git('config', 'filter.up.clean', 'tr a-z A-Z', cwd=m); git('config', 'filter.up.smudge', 'tr A-Z a-z', cwd=m)
    if r.random() < .15: git('config', *r.choice([('core.trustctime', 'false'), ('core.checkStat', 'minimal'), ('core.checkStat', 'default'), ('core.checkStat', 'Minimal')]), cwd=m)
    if r.random() < .04: os.unlink(m + '/.git/HEAD'); os.symlink('refs/heads/main', m + '/.git/HEAD')
    for step in range(5):
        edit(r, m, r.randint(0, 5)); x = r.random()
        if x < .5: git('add', '-A', cwd=m)
        elif x < .7: git('add', r.choice(NAMES), cwd=m)
        elif x < .75: git('add', '-N', '.', cwd=m)
        elif x < .8: git('rm', '-q', '--cached', r.choice(NAMES), cwd=m)
        edit(r, m, r.choice([0, 0, 1, 3])); y = r.random()
        if y < .08: git('checkout', '-q', '--detach', cwd=m)
        elif y < .15: git('checkout', '-q', '-B', f'n{step}/x', cwd=m)
        elif y < .2: git('gc', '-q', cwd=m)
        elif y < .24: git('update-index', r.choice(['--assume-unchanged', '--skip-worktree']), r.choice(NAMES), cwd=m)
        if step == 1: rare(seed, git, NAMES, cwd=m)
        if .24 <= y < .28: git('commit', '-qm', 'side', '--allow-empty', cwd=m); git('branch', '-f', 'side', cwd=m); git('reset', '-q', '--hard', 'HEAD~', cwd=m); git('merge', '--no-commit', '--no-ff', 'side', cwd=m)
        # A clone made shallow later: older commits are still there, but git no longer knows them for parents.
        if r.random() < .12: x = git('rev-parse', '-q', '--verify', r.choice(['HEAD', 'HEAD', 'HEAD~1']), cwd=m); x[0] or open(m + '/.git/shallow', 'wb').write(x[1])
        fresh = r.random() < .5; a = typing(r, m) if EDIT else options(r); sub = r.random() < .15 and os.path.isdir(m + '/s')
        calm()
        for t in (g, o):
            shutil.rmtree(t, ignore_errors=True); shutil.copytree(m, t, symlinks=True)
            if fresh: git('update-index', '-q', '--refresh', cwd=t)
        where = '/s' if sub else ''; inp = r.choice([b'typed\n\nbody\n', b'typed', b'', b'\n# x\n']); e = r.choice([{}] * 6 + [{'GIT_REFLOG_ACTION': 'mine'}, {'GIT_AUTHOR_NAME': 'C O', 'GIT_AUTHOR_EMAIL': 'c@d'}])
        if EDIT: e = {**e, **r.choice(EDITORS)}
        a_, b_ = git('commit', *a, cwd=g + where, inp=inp, env=e), git('commit', *a, cwd=o + where, exe=O, inp=inp, env=e); s, t = shape(g), shape(o)
        if a_ != b_ or s != t: out.append(tell(f'DIFF seed {seed} step {step} commit {a} fresh {fresh} sub {sub} {e}:', a_, b_, s, t))
        shutil.rmtree(m); os.rename(g, m)
        for p in ('MERGE_HEAD', 'MERGE_MSG', 'MERGE_MODE'): r.random() < .5 and os.path.exists(f'{m}/.git/{p}') and os.unlink(f'{m}/.git/{p}')
    shutil.rmtree(w); return out
def special(part, of):
    """What goes to the original must be recognised, and come out the same."""
    bad = []; w = f'{d}/sp{part}'; m = w + '/m'; os.makedirs(m); git('init', '-q', '-b', 'main', cwd=m); open(m + '/a', 'w').write('1'); git('add', '-A', cwd=m); git('commit', '-qm', 'first', cwd=m); open(m + '/a', 'w').write('2'); open(m + '/b', 'w').write('b'); git('add', 'b', cwd=m); open(m + '/tpl', 'w').write('template\n# c\n')
    say = '#!/bin/sh\necho "$(basename $0) $# $(basename "$GIT_INDEX_FILE" | tr -d 0-9) $GIT_EDITOR" >>.git/heard\n'; n = 0
    hooks = {h: say for h in ('pre-commit', 'prepare-commit-msg', 'commit-msg', 'post-commit', 'post-rewrite', 'post-index-change', 'reference-transaction')}
    setups = [({h: t}, (), {}) for h, t in hooks.items()] + [({h: say + 'echo no >&2; exit 1\n'}, (), {}) for h in ('pre-commit', 'prepare-commit-msg', 'commit-msg', 'post-commit')]
    setups += [({'commit-msg': say + 'echo changed >"$1"\n'}, (), {}), ({'pre-commit': say + 'git add a\n'}, (), {}), ({'pre-commit': say + 'echo new >new; touch -d @1700000000 new; git add new\n'}, (), {}), ({'pre-commit': say + 'echo more >>a; touch -d @1700000001 a\n'}, (), {}), ({'pre-commit': say + 'git reset -q\n'}, (), {}), ({'prepare-commit-msg': say + 'echo added >>"$1"\n'}, (), {}), ({'pre-commit': say + 'kill -9 $PPID\n'}, (), {}),
        ({}, ('commit.gpgsign', 'true'), {}), ({}, ('gpg.program', 'false'), {}), ({}, ('commit.template', 'tpl'), {}), ({}, ('commit.template', 'tpl'), {'GIT_EDITOR': 'echo edited >>'}), ({}, (), {'GIT_EDITOR': 'true'}), ({}, (), {'GIT_EDITOR': 'echo typed >'}), ({}, (), {'GIT_EDITOR': 'sh -c "kill -9 $$"'}), ({}, (), {'GIT_EDITOR': 'sh -c "kill -TERM $$"'}), ({}, (), {'GIT_EDITOR': '/nonexistent'})]
    keep = "sed -i 's/^#/./'"; setups += [({}, (), {'GIT_INDEX_FILE': 'alt', 'GIT_EDITOR': keep}), ({}, (), {'GIT_INDEX_FILE': '.git/alt', 'GIT_EDITOR': keep})]
    for files, conf, e in setups[part::of]:
        for a in (['-m', 'x'], ['-qm', 'x', '-n'], ['-qam', 'x'], ['--amend', '--no-edit'], ['-m', 'x', '--', 'a'], [], ['-a'], ['--amend'], ['-S', '-m', 'x'], ['-m', 'x', '-e'], ['-t', 'tpl'], ['-s', '-m', 'x'], ['--fixup', 'HEAD'], ['-C', 'HEAD', '-a'], ['--dry-run'], ['-m', 'x', '--author', 'N <e@f>'], ['-m', 'x', '--date', '2001-02-03T04:05:06Z']):
            n += 1
            for attempt in range(3):
              # As above, a clock tick between the two runs shows once and not again.
              got = []
              for exe in (R, O):
                  t = w + '/t'; shutil.rmtree(t, ignore_errors=True); shutil.copytree(m, t); conf and git('config', *conf, cwd=t); os.makedirs(t + '/.git/hooks', exist_ok=True)
                  'GIT_INDEX_FILE' in e and shutil.copy(t + '/.git/index', f"{t}/{e['GIT_INDEX_FILE']}")
                  for h, text in files.items(): open(f'{t}/.git/hooks/{h}', 'w').write(text); os.chmod(f'{t}/.git/hooks/{h}', 0o755)
                  r = git('commit', *a, cwd=t, exe=exe, env=e); r = (r[0], r[1], b'\n'.join(l for l in r[2].splitlines() if b'gpg: ' not in l)); got.append((r, shape(t)))
              if got[0] == got[1]: break
            # A commit that was killed leaves git's lock behind, and then nothing works until somebody deletes it. Ours goes with the process.
            if got[0][0][0] < 0: [x[1].pop('left') for x in got]
            if got[0] != got[1]: bad.append(tell(f'DIFF special {list(files)} {conf} {e} commit {a}:', got[0][0], got[1][0], got[0][1], got[1][1]))
    return n, bad
if __name__ == '__main__':
    count = int(sys.argv[1]) if sys.argv[1:] else 300
    with cf.ProcessPoolExecutor(16) as pool:
        extra = [pool.submit(special, k, 12) for k in range(0 if EDIT else 12)]; bad = [b for out in pool.map(case, range(count)) for b in out]; n = sum(e.result()[0] for e in extra); wrong = [b for e in extra for b in e.result()[1]]
    seeds = sorted({int(b.split()[2]) for b in bad}); ticks = [x for x in seeds if not case(x) or not again(x)]; bad = [b for b in bad if int(b.split()[2]) not in ticks] + wrong
    print('\n'.join(bad[:int(os.environ.get('SHOW', 7))])); print(f'same: {count * 5} random and {n} special commits, {len(bad)} differences; {len(ticks)} seeds differed once across a clock tick; {len(open(hand, "rb").read().splitlines())} handed to the original'); shutil.rmtree(d, ignore_errors=True)
