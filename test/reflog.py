"""reflog expire and delete: ours against git, on logs of branches that were rewritten, reset, renamed and left behind, over half a year.
Output, exit status, the logs themselves and all refs have to be the same. Args: BIN [SECONDS] [SEED]."""
import os, random, shutil, subprocess, sys, tempfile, time
here = os.path.dirname(os.path.abspath(__file__)); O = os.path.abspath(sys.argv[1]); secs = float(sys.argv[2]) if len(sys.argv) > 2 else 30; r = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 1); G = os.environ.get('GIT', '/usr/bin/git'); end = time.time() + secs
B = tempfile.mkdtemp(prefix='reflog-', dir=os.environ.get('TMPDIR', '/tmp')); E = {'PATH': '/usr/bin:/bin', 'HOME': B, 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_SLOW': '1', 'BLOOD_GIT_ORIGINAL': here + '/exit97', 'LANG': 'C', **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'A'), ('EMAIL', 'a@b'))}}
n = hand = bad = 0; d = B + '/r'
def git(*a): return subprocess.run([G, *a], cwd=d, env=E, capture_output=True)
def state(t): return {os.path.relpath(os.path.join(p, f), t): open(os.path.join(p, f), 'rb').read() for top in ('logs', 'refs', 'worktrees') for p, _, fs in os.walk(t + '/.git/' + top) for f in fs if f != 'index'}
while time.time() < end:
    os.mkdir(d); git('init', '-q', '-b', 'main'); now = int(time.time()); at = now - 200 * 86400 + 40000
    for k in range(r.randrange(3, 16)):
        at = min(now - 50, at + r.randrange(1, 30) * 86400); E['GIT_AUTHOR_DATE'] = E['GIT_COMMITTER_DATE'] = f'{at} +0000'
        open(d + '/f', 'a').write(f'{k}\n'); git('add', '-A'); git('commit', '-qm', f'c{k}'); x = r.random()
        if x < .2: git('commit', '-q', '--amend', '-m', f'again {k}')
        elif x < .35: git('reset', '-q', '--hard', 'HEAD~1')
        elif x < .5: git('checkout', '-q', '-b', f'b{k}', r.choice(['HEAD', 'HEAD~1']))
        elif x < .6: git('checkout', '-q', 'main')
        elif x < .68: open(d + '/f', 'a').write('w\n'); git('stash', '-q')
        elif x < .74: git('branch', '-m', f'n{k}')
        elif x < .8: git('pack-refs', '--all')
        # Of several git takes them as they lie in their folder.
        elif x < .84 and not os.path.exists(d + '/.git/worktrees'): git('worktree', 'add', '-q', '--detach', f'{d}/.git/w{k}')
    if r.random() < .15: git('config', r.choice(['gc.reflogExpire', 'gc.reflogExpireUnreachable']), r.choice(['never', '20.days', '60 days ago', 'now']))
    if r.random() < .1: git('update-ref', 'refs/heads/blob', git('rev-parse', 'HEAD:f').stdout.decode().strip(), '--create-reflog')
    if r.random() < .1: open(d + '/.git/logs/HEAD', 'a').write(r.choice(['junk\n', '1' * 40 + ' ' + '2' * 40 + ' A <a@b> 1 +0000\n']))
    refs = git('for-each-ref', '--format=%(refname:short)').stdout.decode().split() + ['HEAD']; when = lambda: r.choice(['now', 'all', 'never', '10.days', '30.days.ago', '90.days', '100 days ago', '2.weeks.ago'])
    for _ in range(6):
        some = lambda: [o for o, p in (('--rewrite', .3), ('--updateref', .3), ('--verbose', .4), (r.choice(['-n', '--dry-run']), .15)) if r.random() < p]
        if r.random() < .5: a = ['expire', *some(), *[o for o, p in (('--expire=' + when(), .6), ('--expire-unreachable=' + when(), .5), ('--stale-fix', .05)) if r.random() < p], *(r.choice([['--all'], ['--all'], ['--all', '--single-worktree']]) if r.random() < .6 else r.sample(refs, min(len(refs), r.randrange(1, 3))) + r.choice([[], [], [], ['nope']]))]
        else: a = ['delete', *some(), *[f'{r.choice(refs)}@{{{r.choice([0, 0, 1, 1, 2, 3, 5, 99, "20.days.ago", "3.days.ago", "yesterday"])}}}' for _ in range(r.choice([1, 1, 1, 2]))], *r.choice([[], [], [], [], [], ['main'], ['nope@{0}'], ['@{1}']])]
        got = []
        for exe in (G, O):
            t = B + '/t'; shutil.copytree(d, t, symlinks=True); z = subprocess.run([exe, 'reflog', *a], cwd=t, env=E, capture_output=True); got.append((z.returncode, z.stdout, z.stderr, state(t))); shutil.rmtree(t)
        n += 1; x, y = got
        if y[0] == 97: hand += 1; os.environ.get('HANDS') and print('HAND', a); continue
        if x != y:
            bad += 1
            if bad <= int(os.environ.get('SHOW', 3)): print('DIFF', a, x[:1] + x[2:3], y[:1] + y[2:3], [l for l in zip(x[1].split(b'\n'), y[1].split(b'\n')) if l[0] != l[1]][:4]); [print('  ', k, '\n   git ', x[3].get(k, b'')[-400:], '\n   ours', y[3].get(k, b'')[-400:]) for k in sorted({*x[3], *y[3]}) if x[3].get(k) != y[3].get(k)][:2]
    shutil.rmtree(d)
print(f'reflog: {n} calls, {hand} handed over, {bad} differ'); shutil.rmtree(B)
