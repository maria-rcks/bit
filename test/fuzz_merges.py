"""fuzz_merges.py BIN SECONDS SEED: `show` and `log` of random merges with two and three parents, then `diff` and `status` in the middle of
conflicts from `merge`, `cherry-pick` and `rebase`, against git. SHOW says how many wrong answers to print."""
import os, random, shutil, subprocess, sys, tempfile, time
B, secs, seed = os.path.abspath(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]); r = random.Random(seed); D = tempfile.mkdtemp(prefix='merges-', dir=os.environ.get('TMPDIR', '/tmp')); T = D + '/w'
G = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); G = G if os.path.exists(G) else '/usr/bin/git'
E = {'PATH': '/usr/bin:/bin', 'HOME': D, 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_ORIGINAL': D + '/trap', **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'), ('DATE', '1700000000 +0000'))}}
open(D + '/trap', 'w').write('#!/bin/sh\nexit 97\n'); os.chmod(D + '/trap', 0o755)
def g(*a): return subprocess.run([G, *a], cwd=T, env=E, capture_output=True)
W = ['a', 'b', '', 'fn x() {', '}', '  y', 'zz', 'tail', '1', '2']
def edit(l):
    for _ in range(r.choice([0, 1, 1, 2, 3])):
        k = r.randrange(len(l) + 1); x = r.random()
        if x < .4: l[k:k] = [r.choice(W) for _ in range(r.randrange(1, 4))]
        elif x < .7: del l[k:k + r.randrange(1, 4)]
        else: l[k:k + r.randrange(1, 3)] = [r.choice(W) + str(r.randrange(5))]
    return l
N = ['f', 'd/g', 'h.c', 'd/e/i', 'k k', 'ü']
def wr(p, l, nl=True): os.makedirs(os.path.dirname(T + '/' + p) or T, exist_ok=True); open(T + '/' + p, 'w').write('\n'.join(l) + ('\n' if nl and l else ''))
def rd(p): return open(T + '/' + p, errors='replace').read().split('\n')[:-1] if os.path.exists(T + '/' + p) else []
def mess():
    for p in N:
        x = r.random()
        if x < .5: wr(p, edit(rd(p)), r.random() < .9)
        elif x < .56 and os.path.exists(T + '/' + p): os.unlink(T + '/' + p)
        elif x < .6 and os.path.exists(T + '/' + p): os.chmod(T + '/' + p, r.choice([0o644, 0o755]))
        elif x < .63 and os.path.exists(T + '/' + p): os.rename(T + '/' + p, T + '/' + p + '2')
        elif x < .65: open(T + '/' + p, 'wb').write(b'a\0' + os.urandom(2)) if os.path.isdir(os.path.dirname(T + '/' + p)) else 0
def merges(end):
    OPT = [[], [], ['-U1'], ['-U2'], ['-c', '-U1'], ['--stat'], ['--stat', '-p'], ['--summary'], ['--summary', '-p'], ['--raw'], ['--raw', '-p'], ['--name-only'], ['--name-status'], ['--numstat'], ['--shortstat', '-p'], ['-c'], ['--cc'], ['-c', '--stat', '-p'], ['--raw', '--stat'], ['--color=always'], ['--color=always', '-c'], ['--full-index'], ['-s'], ['--format=%h'], ['--oneline'], ['--pretty=format:%h'], ['--format='], ['--no-renames'], ['-z', '--raw'], ['-m'], ['--first-parent'], ['--patch-with-raw'], ['--no-prefix'], ['--name-only', '--oneline'], ['--stat', '--oneline'], ['--abbrev-commit'], ['--decorate']]
    n = hand = bad = 0; why = {}
    while time.time() < end:
        shutil.rmtree(T, ignore_errors=True); os.makedirs(T); g('init', '-q', '-b', 'main')
        for p in N: wr(p, [r.choice(W) + r.choice(['', str(i)]) for i in range(r.randrange(0, 40))])
        g('add', '-A'); g('commit', '-qm', 'base'); sides = ['s%d' % i for i in range(r.choice([1, 1, 1, 2]))]
        for s in sides: g('checkout', '-qb', s, 'main'); mess(); g('add', '-A'); g('commit', '-qm', s, '--allow-empty')
        g('checkout', '-q', 'main'); mess(); g('add', '-A'); g('commit', '-qm', 'main', '--allow-empty'); g('merge', '--no-commit', '-X', 'ours', sides[0])
        if r.random() < .5: mess()
        g('add', '-A'); t = g('write-tree').stdout.decode().strip(); g('reset', '-q', '--merge'); c = g('commit-tree', t, '-p', 'main', *[x for s in sides for x in ('-p', s)], '-m', 'merge\n\nbody').stdout.decode().strip(); g('reset', '-q', '--hard', c)
        if r.random() < .3: g('gc', '-q')
        for _ in range(14):
            a = [r.choice(['show', 'show', 'show', 'log']), *r.choice(OPT)]
            if a[0] == 'log': a += r.choice([['-1'], ['-2'], ['--cc'], ['-c', '-1'], ['--cc', '-1']])
            a += r.choice([[], [], ['HEAD'], ['--', 'f'], ['--', 'd'], ['--', 'd/g', 'h.c'], ['--', 'k k2', 'ü']])
            j = subprocess.run([B, *a], cwd=T, env=E, capture_output=True); n += 1
            if j.returncode == 97: hand += 1; k = ' '.join(a); why[k] = why.get(k, 0) + 1; continue
            o = g(*a)
            if (o.returncode, o.stdout, o.stderr) != (j.returncode, j.stdout, j.stderr):
                bad += 1
                if bad <= int(os.environ.get('SHOW', 3)):
                    x, y = o.stdout.split(b'\n'), j.stdout.split(b'\n'); i = next((i for i in range(max(len(x), len(y))) if x[i:i + 1] != y[i:i + 1]), 0)
                    print("WRONG", a, o.returncode, j.returncode, o.stderr[-100:], j.stderr[-300:]); print(' git:', *x[max(0, i - 6):i + 9], sep='\n   '); print(' ours:', *y[max(0, i - 6):i + 9], sep='\n   ', flush=True)
    return (dict(calls=n, handed=hand, WRONG=bad), sorted(why.items(), key=lambda x: -x[1])[:8])
def conflicts(end):
    OPT = [[], [], [], [], ['--stat'], ['--stat', '-p'], ['--name-only'], ['--name-status'], ['--numstat'], ['--shortstat'], ['--cached'], ['--cached', '--stat'], ['--cached', '--name-status'], ['--cached', '--name-only'], ['HEAD'], ['HEAD', '--stat'], ['HEAD', '--name-status'], ['--ours'], ['--theirs'], ['--base'], ['--theirs', '--stat'], ['-c'], ['--cc'], ['--quiet'], ['--exit-code', '--name-only'], ['--check'], ['--name-only', '--diff-filter=U'], ['--diff-filter=U'], ['--diff-filter=M', '--name-status'], ['--color=always'], ['-0'], ['--full-index'], ['--stat', '--cached', 'HEAD'], ['main'], ['s0'], ['main', 's0']]
    n = hand = bad = conf = 0; why = {}
    while time.time() < end:
        shutil.rmtree(T, ignore_errors=True); os.makedirs(T); g('init', '-q', '-b', 'main')
        for p in N: wr(p, [r.choice(W) + r.choice(['', str(i)]) for i in range(r.randrange(0, 40))])
        g('add', '-A'); g('commit', '-qm', 'base'); g('checkout', '-qb', 's0', 'main'); mess(); g('add', '-A'); g('commit', '-qm', 's', '--allow-empty')
        g('checkout', '-q', 'main'); mess(); g('add', '-A'); g('commit', '-qm', 'main', '--allow-empty')
        m = g(*r.choice([['merge', 's0'], ['merge', 's0'], ['cherry-pick', 's0'], ['rebase', 's0']]))
        if b' ' not in b'\n'.join(l for l in g('ls-files', '-u').stdout.split(b'\n')): continue
        conf += 1; x = r.random()
        if x < .5: mess()
        if x < .2: g('add', r.choice(N))
        if .4 < x < .6: g('checkout', r.choice(['--ours', '--theirs']), '--', r.choice(N))
        for _ in range(14):
            a = [r.choice(['diff'] * 6 + ['status']), *r.choice(OPT)]; a = a if a[0] == 'diff' else r.choice([['status'], ['status', '-s'], ['status', '--porcelain=v2', '-b']])
            a += r.choice([[], [], [], ['--', 'f'], ['--', 'd'], ['--', 'd/g', 'h.c']]) if a[0] == 'diff' else []
            j = subprocess.run([B, *a], cwd=T, env=E, capture_output=True); n += 1
            if j.returncode == 97: hand += 1; k = ' '.join(a) + (j.stderr.decode().split('\n')[0] if os.environ.get('WHY') else ''); why[k] = why.get(k, 0) + 1; continue
            o = g(*a)
            if (o.returncode, o.stdout, o.stderr) != (j.returncode, j.stdout, j.stderr):
                bad += 1
                if bad <= int(os.environ.get('SHOW', 3)):
                    x, y = o.stdout.split(b'\n'), j.stdout.split(b'\n'); i = next((i for i in range(max(len(x), len(y))) if x[i:i + 1] != y[i:i + 1]), 0)
                    print('WRONG', a, o.returncode, j.returncode, o.stderr[-100:], j.stderr[-300:]); print(' git:', *x[max(0, i - 6):i + 6], sep='\n   '); print(' ours:', *y[max(0, i - 6):i + 6], sep='\n   ', flush=True)
    return (dict(conflicts=conf, calls=n, handed=hand, WRONG=bad), sorted(why.items(), key=lambda x: -x[1])[:14])
x = merges(time.time() + secs / 2); y = conflicts(time.time() + secs / 2); shutil.rmtree(D); print('merges', *x); print('conflicts', *y); print('WRONG', x[0]['WRONG'] + y[0]['WRONG'])
