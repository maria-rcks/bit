"""config.py BIN SECONDS SEED: random changes of config files and questions about them, by git and ours; answers and files are compared."""
import os, random, shutil, subprocess, sys, tempfile, time
B, secs, seed = os.path.abspath(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]); r = random.Random(seed); D = tempfile.mkdtemp(prefix='config-', dir=os.environ.get('TMPDIR', '/tmp')); G = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); G = G if os.path.exists(G) else '/usr/bin/git'
open(D + '/trap', 'w').write('#!/bin/sh\nexit 97\n'); os.chmod(D + '/trap', 0o755)
LINES = ['[a]', '[A "Sub"]', '[a "sub.x"]', '[b]', '[c "q\\"z"]', '\tk = v', '\tk = "v w" ; note', '  K=1', '\tk', 'key = a \\\n  more', '# word', '; word', '', '\tn = 12k', '\tt = yes', '\tk = two', '[b] k = inline', '\tn = -3  ', '\tx = "a#b"', '\tx = a\\tb\\n', '\tp = ~/z']
NAMES = ['a.k', 'a.K', 'A.Sub.k', 'a.Sub.key', 'a.sub.x.k', 'b.k', 'b.n', 'b.t', 'c.q"z.k', 'new.k', 'new.S p.k', 'a.x', 'a.p', 'a.nope', 'a.n', 'nokey', 'a.', '.k', 'a.b_c', 'a-b.k-2', 'a.2k']
VALUES = ['v', '1', 'x y', ' lead', 'tail ', 'a;b', 'a#b', 'q"q', 'back\\slash', 'tab\there', 'nl\nhere', '', 'yes', 'no', '3k', 'two', '~/q', 'ü', '-5', 'a\rb']
def ask():
    n = r.choice(NAMES); v = r.choice(VALUES); t = r.choice([[], [], [], ['--bool'], ['--int'], ['--type=bool-or-int'], ['--type=path']]); w = r.choice([[], [], ['v'], ['^1'], ['!v'], ['t.o']])
    return r.choice([lambda: [*t, n, v], lambda: ['set', *t, n, v], lambda: ['--add', n, v], lambda: ['set', '--append', n, v], lambda: ['--replace-all', n, v, *w], lambda: [n, v, *(w or ['v'])], lambda: ['set', '--all', n, v], lambda: ['--unset', n, *w], lambda: ['--unset-all', n, *w], lambda: ['unset', '--all', n], lambda: ['unset', n], lambda: ['set', '--all', '--value=v', n, v], lambda: ['unset', '--fixed-value', '--value=v', n],
        lambda: ['--rename-section', r.choice(['a', 'a.Sub', 'b', 'c.q"z', 'zz']), r.choice(['a', 'n w', 'nn', 'b.Q'])], lambda: ['--remove-section', r.choice(['a', 'a.Sub', 'b', 'c.q"z', 'zz', 'a.sub.x'])],
        lambda: ['--get', *t, n, *w], lambda: ['--get-all', *t, n, *w], lambda: ['get', '--all', *t, n], lambda: [*t, n], lambda: ['-l'], lambda: ['-lz'][:0] + ['-l', '-z'], lambda: ['list', '--name-only'], lambda: ['--get-regexp', r.choice(['^a', 'K$', 'sub', '.*', 'a\\.k']), *w], lambda: ['get', '--regexp', *r.choice([[], ['--all'], ['--show-names'], ['--all', '--show-names']]), '^a'], lambda: ['--get', '--default', 'dd', n], lambda: ['list', '--show-origin'], lambda: ['list', '--type=bool']])()
n = bad = hand = 0; end = time.time() + secs
while time.time() < end:
    text = '\n'.join(r.choice(LINES[:5] + LINES) if i else r.choice(LINES[:5]) for i in range(r.randrange(0, 14))) + r.choice(['\n', '\n', '\n', ''])
    if r.random() < .0: text = text.replace('\n', '\r\n')
    open(D + '/f', 'w', newline='').write(text); log = []
    for _ in range(6):
        a = ask(); was = open(D + '/f', newline='').read(); got = []
        for g in (G, B):
            open(D + '/f', 'w', newline='').write(was); p = subprocess.run([g, 'config', *a[:1], *(['-f', 'f']), *a[1:]] if a[0] in ('set', 'unset', 'list', 'get') else [g, 'config', '-f', 'f', *a], cwd=D, env={'PATH': '/usr/bin:/bin', 'HOME': D, 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CEILING_DIRECTORIES': D, 'BLOOD_GIT_ORIGINAL': D + '/trap'}, capture_output=True)
            got.append((p.returncode, p.stdout, p.stderr.replace(b'\nusage: ', b'\0').split(b'\0')[0].rstrip(), open(D + '/f', newline='').read() if os.path.exists(D + '/f') else None)); os.path.exists(D + '/f.lock') and got.append('lock left')
        n += 1; log.append(a)
        if len(got) > 1 and got[1][0] == 97: hand += 1; os.environ.get('HANDS') and print('HAND', a, repr(was)[:200], got[0]); open(D + '/f', 'w', newline='').write(got[0][3] or ''); continue
        if got[0] != got[1]:
            bad += 1
            if bad <= int(os.environ.get('SHOW', 5)): print('WRONG', a, repr(was), *map(repr, got), sep='\n   ')
        open(D + '/f', 'w', newline='').write(got[0][3] or '')
print(dict(calls=n, handed=hand, WRONG=bad)); shutil.rmtree(D)
