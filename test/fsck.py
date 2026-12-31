"""fsck: ours against git, on random repositories with loose and packed objects, tags, stashes, worktrees and lost commits, whole and with
damage of every kind: files gone, cut, empty, changed or in the place of others, refs and reflogs that lead nowhere, objects without form.
Exit status and words have to be the same; in what order lines of the same kind come is counted apart. Args: BIN [SECONDS] [SEED]."""
import os, random, re, shutil, subprocess, sys, tempfile, time, zlib, hashlib
here = os.path.dirname(os.path.abspath(__file__)); O = os.path.abspath(sys.argv[1]); secs = float(sys.argv[2]) if len(sys.argv) > 2 else 40; seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1; G = os.environ.get('GIT', '/usr/bin/git'); r = random.Random(seed); end = time.time() + secs; SHOW = int(os.environ.get('SHOW', 3))
B = tempfile.mkdtemp(prefix='fsck-', dir=os.environ.get('TMPDIR', '/tmp')); E = {'PATH': '/usr/bin:/bin', 'HOME': B, 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_SLOW': '1', 'BLOOD_GIT_ORIGINAL': here + '/exit97', 'LANG': 'C', **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'A'), ('EMAIL', 'a@b'), ('DATE', '1700000000 +0000'))}}
n = bad = order = hand = 0
def git(*a, i=b'', cwd=None, date=0): return subprocess.run([G, *a], cwd=cwd or d, env={**E, 'GIT_COMMITTER_DATE': f'{1700000000 + date} +0000'}, input=i, capture_output=True)
def loose(): return [os.path.join(p, f) for p, _, fs in [*os.walk(d + '/.git/objects'), *os.walk(d + '/.git/lender')] for f in fs if re.fullmatch('[0-9a-f]{38}', f)]
def put(kind, body): raw = kind + b' %d\0' % len(body) + body; h = hashlib.sha1(raw).hexdigest(); p = f'{d}/.git/objects/{h[:2]}/{h[2:]}'; os.makedirs(os.path.dirname(p), exist_ok=True); os.path.exists(p) or open(p, 'wb').write(zlib.compress(raw)); return h
def damage():
    x = r.random(); L = loose()
    if x < .6 and L:
        p = r.choice(L); os.chmod(p, 0o644); k = open(p, 'rb').read(); how = r.randrange(6)
        if how == 0: os.unlink(p)
        elif how == 1: open(p, 'wb').write(k[:r.randrange(len(k))])
        elif how == 2: b = bytearray(k); b[r.randrange(len(b))] ^= 1 << r.randrange(8); open(p, 'wb').write(b)
        elif how == 3: shutil.copy(r.choice(L), p + 'x'); os.replace(p + 'x', p)
        elif how == 4: open(p, 'ab').write(b'more')
        else: open(p, 'wb').write(zlib.compress(b'blob 3\0abcd'))
        return ('loose', how, p[-41:])
    if x < .75:
        f = r.choice(['refs/heads/zz', 'refs/heads/main', 'refs/tags/zz', 'refs/other', 'HEAD', 'logs/HEAD']); v = r.choice(['1' * 40, 'junk', '', 'ref: refs/heads/nowhere', git('rev-parse', 'HEAD^{tree}').stdout.decode().strip(), git('rev-parse', 'HEAD~1').stdout.decode().strip()])
        if f == 'HEAD' and not re.fullmatch('[0-9a-f]{40}|ref.*', v): v = '1' * 40
        if f == 'logs/HEAD': v = '1' * 40 + ' ' + '2' * 40 + ' A <a@b> 1700000000 +0000\tx'
        os.makedirs(f'{d}/.git/logs', exist_ok=True); open(f'{d}/.git/{f}', 'a' if f.startswith('logs') else 'w').write(v + '\n'); return ('ref', f, v[:20])
    if x < .8: open(d + '/.git/index', 'r+b').truncate(r.choice([0, 10])); return ('index',)
    b, t = git('rev-parse', 'HEAD:f0').stdout.decode().strip()[:40], git('rev-parse', 'HEAD^{tree}').stdout.decode().strip()[:40]
    if len(b) != 40 or len(t) != 40: return None
    who = r.choice([b'A <a@b> 1 +0000', b'A <a@b> 01 +0000', b'<a@b> 1 +0000', b'A <a@b> 1', b'A a@b 1 +0000']); e = lambda m, name, i: m + b' ' + name + b'\0' + bytes.fromhex(i)
    h = r.choice([lambda: put(b'commit', b'tree ' + t.encode() + b'\nauthor ' + who + b'\ncommitter A <a@b> 1 +0000\n\nm\n'), lambda: put(b'commit', b'tree ' + t.encode() + b'\nauthor A <a@b> 1 +0000\ncommitter ' + who + b'\n\nm\n'),
        lambda: put(b'tree', b''.join(e(m, r.choice([b'a', b'a.b', b'b', b'.git', b'..', b'c/d', b'a-b', b'.gitmodules']), r.choice([t, t, '2' * 40] if m == b'40000' else [b, b, '0' * 40, '1' * 40])) for m in r.choices([b'100644', b'100644', b'100755', b'40000', b'120000', b'100664', b'0100644', b'160000'], k=r.randrange(1, 5)))),
        lambda: put(b'tag', b'object ' + r.choice([b + '\ntype blob', t + '\ntype tree', '1' * 40 + '\ntype commit']).encode() + b'\ntag ' + r.choice([b'x', b'a..b']) + b'\n' + r.choice([b'', b'tagger ' + who + b'\n']) + b'\nm\n')])()
    if r.random() < .5: open(d + '/.git/refs/' + r.choice(['heads/odd', 'tags/odd']), 'w').write(h + '\n')
    return ('formless', h)
while time.time() < end:
    d = B + '/r'; os.mkdir(d); git('init', '-q', '-b', 'main'); did = []
    for k in range(r.randrange(1, 12)):
        for _ in range(r.randrange(1, 4)): p = d + '/' + r.choice(['f0', 'f1', 's/f2', 's/t/f3', 'x' + str(r.randrange(9))]); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').write('\n'.join(str(r.randrange(99)) for _ in range(r.randrange(1, 40))) + '\n')
        open(d + '/f0', 'a').write(f'{k}\n'); git('add', '-A'); git('commit', '-qm', f'c{k}', date=k)
        x = r.random()
        if x < .15: git('checkout', '-q', '-b', f'b{k}', r.choice(['HEAD', 'HEAD~1', 'main']))
        elif x < .25: git('merge', '-q', '-s', 'ours', '--no-edit', r.choice(['main', f'b{k - 1}']))
        elif x < .33: git('tag', '-am', 'x', f't{k}')
        elif x < .4: git('commit', '-q', '--amend', '-m', 'amended', date=k)
        elif x < .46: open(d + '/f0', 'a').write('w\n'); git('stash', '-q'); r.random() < .5 and git('stash', 'drop', '-q')
        elif x < .52: git('reset', '-q', '--hard', 'HEAD~1')
        elif x < .58: git('repack', *r.choice([['-dq'], ['-adq'], ['-adfq', '--depth=9']]))
        elif x < .62: git('gc', '-q')
        elif x < .65: git('worktree', 'add', '-q', f'{d}/.git/w{k}', '--detach')
    if r.random() < .3: git('hash-object', '-w', '--stdin', i=b'lost %d' % r.randrange(99))
    if r.random() < .15: git('repack', '-dq'); git('multi-pack-index', 'write')
    if r.random() < .25: shutil.rmtree(d + '/.git/logs', ignore_errors=True)
    if r.random() < .1: git('add', '-A'); git('rm', '-q', '--cached', 'f1')
    if r.random() < .25:
        # Some of it, or all, is lent by another folder.
        own, far = d + '/.git/objects', d + '/.git/lender/objects'; os.makedirs(far + '/pack'); share = r.choice([1, .5])
        for x in os.listdir(own):
            if len(x) == 2 and r.random() < share: shutil.move(f'{own}/{x}', f'{far}/{x}')
        for p in sorted({x.rsplit('.', 1)[0] for x in os.listdir(own + '/pack') if x.startswith('pack-')}) if not os.path.exists(own + '/pack/multi-pack-index') else ():
            if r.random() < share: [os.rename(f'{own}/pack/{x}', f'{far}/pack/{x}') for x in os.listdir(own + '/pack') if x.startswith(p + '.')]
        os.makedirs(own + '/info', exist_ok=True); open(own + '/info/alternates', 'w').write(r.choice([far, '../lender/objects']) + '\n')
    if r.random() < .6: did = [damage() for _ in range(r.choice([1, 1, 1, 2, 3]))]
    if r.random() < .08: git('config', r.choice(['fsck.zeroPaddedFilemode', 'fsck.badEmail', 'fsck.missingEmail', 'fsck.nullSha1']), r.choice(['ignore', 'warn', 'error']))
    for _ in range(4):
        a = [o for o, p in (('--full', .1), ('--no-full', .05), ('--strict', .15), ('--unreachable', .2), ('--no-dangling', .15), ('--connectivity-only', .15), ('--no-reflogs', .2), ('--root', .1), ('--tags', .1), ('--cache', .1), ('--name-objects', .15), ('--verbose', .1), ('--lost-found', .08), ('--progress', .05)) if r.random() < p] + (r.choice([['HEAD'], ['main', 'HEAD~1'], ['nope'], ['1' * 40]]) if r.random() < .08 else [])
        # Then git goes by types it hasn't looked at, and finds out later or never.
        if '--connectivity-only' in a and any(x and (x[0] == 'formless' or x[0] == 'loose' and x[1] in (3, 5)) for x in did): a.remove('--connectivity-only')
        # What git takes out of packs then on its way is in no list of ours.
        if '--no-full' in a and '--verbose' in a: a.remove('--verbose')
        got = []
        for exe in (G, O):
            shutil.rmtree(d + '/.git/lost-found', ignore_errors=True); z = subprocess.run([exe, 'fsck', *a], cwd=d, env=E, capture_output=True); lost = sorted((f, open(os.path.join(p, f), 'rb').read()) for p, _, fs in os.walk(d + '/.git/lost-found') for f in fs); got.append((z.returncode, z.stdout, z.stderr, lost))
        n += 1; x, y = got
        if y[0] == 97: hand += 1; print('HAND', a, did, x[0], x[2][:200]) if os.environ.get('HANDS') else None; continue
        if x == y: continue
        S = lambda b: sorted(l for l in b.replace(b'\r', b'\n').split(b'\n') if not re.search(rb': +\d+% \(', l))
        if (x[0], S(x[1]), S(x[2]), x[3]) == (y[0], S(y[1]), S(y[2]), y[3]): order += 1; continue
        bad += 1
        if bad <= SHOW:
            print('DIFF', a, did, x[0], y[0])
            for q, s, t in (('out', x[1], y[1]), ('err', x[2], y[2])):
                A, C = S(s), S(t); print(*[f'  {q} git  {l.decode("utf8", "replace")[:230]}' for l in A if l not in C or A.count(l) > C.count(l)][:6], *[f'  {q} ours {l.decode("utf8", "replace")[:230]}' for l in C if l not in A or C.count(l) > A.count(l)][:6], sep='\n')
            if os.environ.get('KEEP'): shutil.copytree(d, f"{os.environ['KEEP']}/{seed}-{bad}", symlinks=True)
    shutil.rmtree(d)
print(f'fsck: {n} calls, {hand} handed over, {bad} differ, {order} only in the order of lines'); shutil.rmtree(B)
