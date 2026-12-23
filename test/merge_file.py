"""merge-file: ours against real git on random texts, both line diffs, every style. Text and exit status have to
be the same. The histogram diff and the merge itself are what `merge` uses for the content of files."""
import concurrent.futures as cf, os, random, shutil, subprocess, sys, tempfile
home = os.path.expanduser('~'); R = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/dist/git'); d = tempfile.mkdtemp(prefix='mf-', dir='/dev/shm'); hand = d + '/hand'; open(hand, 'w').close()
env = {'PATH': os.environ['PATH'], 'HOME': d, 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_ORIGINAL': os.path.dirname(os.path.abspath(__file__)) + '/original.sh', 'HANDOFF': hand}
def text(r, n, w): return [r.choice(w) for _ in range(n)]
def change(r, l, w, k):
    l = list(l)
    for _ in range(k):
        i = r.randint(0, len(l)); x = r.random()
        if x < .35: l[i:i] = text(r, r.randint(1, 4), w)
        elif x < .6: del l[i:i + r.randint(1, 5)]
        elif x < .9: l[i:i + r.randint(1, 4)] = text(r, r.randint(1, 4), w)
        else: j = r.randint(0, len(l)); b = l[i:i + 6]; del l[i:i + 6]; l[j:j] = b
    return l
def case(seed):
    r = random.Random(seed); w = f'{d}/{seed}'; os.makedirs(w); subprocess.run([R, 'init', '-q', w], env=env); bad = []; n = 0
    if r.random() < .1: subprocess.run([R, 'config', 'merge.conflictStyle', r.choice(['diff3', 'zdiff3', 'merge'])], cwd=w, env=env)
    for step in range(12):
        words = [b'%d\n' % k for k in range(r.choice([2, 5, 30, 400]))] + [b'\n'] * r.choice([0, 1, 4]) + [b'}\n', b'  {\n'] * r.choice([0, 2])
        if r.random() < .15: words = [x[:-1] + b'\r\n' for x in words]
        if r.random() < .05: words += [b'odd\r\n']
        old = text(r, r.choice([0, 1, 3, 10, 40, 300]), words); a = change(r, old, words, r.randint(0, 5)); b = change(r, old, words, r.randint(0, 5))
        if r.random() < .2: b = change(r, a, words, 1)
        t = [b''.join(x) for x in (a, old, b)]; t = [x[:-1] if r.random() < .1 else x for x in t]
        o = r.choice([[], [], ['--diff3'], ['--zdiff3'], ['--ours'], ['--theirs'], ['--union']]) + r.choice([[], ['--diff-algorithm=histogram'], ['--diff-algorithm=histogram'], ['--diff-algorithm=minimal'], ['--diff-algorithm=myers']]) + r.choice([[], [], ['--marker-size=9'], ['-L', 'me'], ['-L', 'x y', '-L', '', '-L', 'z']]) + r.choice([['-p'], []]) + r.choice([[], ['-q']])
        got = []
        for exe in (R, O):
            for f, x in zip('abc', t): open(f'{w}/{f}', 'wb').write(x)
            p = subprocess.run([exe, 'merge-file', *o, 'a', 'b', 'c'], cwd=w, env=env, capture_output=True); got.append((p.returncode, p.stdout, p.stderr, open(w + '/a', 'rb').read()))
        n += 1
        if got[0] != got[1]: bad.append(f'DIFF seed {seed} step {step} {o}: exit {got[0][0]} / {got[1][0]} {got[1][2]!r} sizes {[len(x) for x in t]} | ' + (f'{t} git {got[0][1:]} ours {got[1][1:]}'[:900] if sum(map(len, t)) < 300 else ''))
    shutil.rmtree(w); return n, bad
with cf.ProcessPoolExecutor(16) as pool: got = list(pool.map(case, range(int(sys.argv[1]) if sys.argv[1:] else 400)))
bad = [b for _, x in got for b in x]; print('\n'.join(sorted(bad, key=len)[:int(os.environ.get('SHOW', 5))])); print(f'same: {sum(n for n, _ in got)} texts merged, {len(bad)} differences; {len(open(hand).readlines())} handed to the original'); shutil.rmtree(d)
