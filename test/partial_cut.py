"""Partial clones whose remote fails: gone, without an object it once had, or cut off after any number of bytes. A command that needs the missing
files has to end with a message and a status that isn't 0, and leave index, files, refs and locks as they were; once the remote is well again the
same command works. The program needs git-bit-https beside it, or BLOOD_GIT_HTTPS names one. There is no other git to help. Args: BIN [SECONDS] [SEED]. SHOW failures are printed."""
import collections, os, random, re, shutil, socket, subprocess, sys, tempfile, threading, time
here = os.path.dirname(os.path.abspath(__file__)); O = os.path.abspath(sys.argv[1]); LONG = float(sys.argv[2]) if len(sys.argv) > 2 else 40; r = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 1); G = os.environ.get('GIT', '/usr/bin/git'); d = tempfile.mkdtemp(prefix='cut-', dir='/dev/shm'); os.mkdir(d + '/srv')
env = {'PATH': '/usr/bin:/bin', 'HOME': d, 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_EDITOR': 'true', 'BLOOD_GIT_ORIGINAL': here + '/exit97', **{k: os.environ[k] for k in ('BLOOD_GIT_HTTPS',) if k in os.environ}, **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'), ('DATE', '1700000000 +0000'))}}
def run(*a, exe=G, cwd): return subprocess.run([exe, *a], cwd=cwd, env=env, capture_output=True, timeout=60)
s = d + '/srv/far'; os.mkdir(s); run('init', '-q', '-b', 'main', cwd=s); [run('config', f'uploadpack.{k}', 'true', cwd=s) for k in ('allowFilter', 'allowAnySHA1InWant')]
def change(c):
    for f in ('top', 'a/f', 'a/b/g', f'c/n{c}'): os.makedirs(os.path.dirname(f'{s}/{f}'), exist_ok=True); open(f'{s}/{f}', 'w').write(''.join(f'{f} {i} {r.random() if i == c * 3 else ""}\n' for i in range(60)))
    # What doesn't compress makes the pack long enough to be cut in many places.
    open(s + '/noise', 'wb').write(r.randbytes(30000)); run('add', '-A', cwd=s); run('commit', '-qm', f'c{c}', cwd=s)
[change(c) for c in range(6)]; run('checkout', '-q', '-b', 'side', 'HEAD~3', cwd=s); change(9); run('checkout', '-q', 'main', cwd=s)
p = subprocess.Popen([sys.executable, '-I', here + '/https_server.py', d + '/srv', '--git', G], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True); port = int(p.stdout.readline())
class Relay(threading.Thread):
    """Passes everything on, until `left` bytes have come back from the server. Then it hangs up, softly or with a reset."""
    def __init__(x): super().__init__(daemon=True); x.s = socket.create_server(('127.0.0.1', 0)); x.port = x.s.getsockname()[1]; x.left = None; x.hard = False; x.sent = 0
    def run(x):
        while True: c = x.s.accept()[0]; threading.Thread(target=x.talk, args=(c,), daemon=True).start()
    def talk(x, c):
        f = socket.create_connection(('127.0.0.1', port))
        def up():
            try:
                while b := c.recv(65536): f.sendall(b)
                f.shutdown(socket.SHUT_WR)
            except OSError: pass
        threading.Thread(target=up, daemon=True).start()
        try:
            while b := f.recv(4096):
                if x.left is not None:
                    if len(b) >= x.left:
                        c.sendall(b[:x.left]); x.left = 0
                        if x.hard: c.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, b'\1\0\0\0\0\0\0\0')
                        break
                    x.left -= len(b)
                c.sendall(b); x.sent += len(b)
        except OSError: pass
        for q in (c, f):
            # Reading ends in the other thread too, or the close would wait for it. After a hard end no goodbye is sent.
            try: q.shutdown(socket.SHUT_RDWR if q is f or not x.hard else socket.SHUT_RD)
            except OSError: pass
            q.close()
relay = Relay(); relay.start(); near = d + '/near'; run('clone', '-q', '--filter=blob:none', f'http://127.0.0.1:{relay.port}/far', near, cwd=d); run('config', 'gc.auto', '0', cwd=near); run('branch', 'side', 'origin/side', cwd=near)
def state(w):
    out = {}
    for q, _, fs in os.walk(w):
        for f in fs:
            n = f'{q}/{f}'[len(w):]
            # New packs may come, but only whole ones, and results of a merge that nothing names yet.
            if '/.git/objects/pack/pack-' in n or re.fullmatch('/.git/objects/../.{38}', n): continue
            out[n] = open(q + '/' + f, 'rb').read() if n != '/.git/index' else None
    out['index'] = run('ls-files', '-s', '-v', cwd=w).stdout; return out
CASES = [['checkout', '-q', 'side'], ['switch', '-q', '--detach', 'HEAD~2'], ['checkout', 'HEAD~3', '--', 'a'], ['restore', '-s', 'HEAD~2', '.'], ['restore', '-SW', '-s', 'HEAD~2', 'top'], ['reset', '-q', '--hard', 'HEAD~2'], ['reset', '-q', '--keep', 'HEAD~2'], ['merge', '-q', '--no-edit', 'side'], ['cherry-pick', 'side'], ['revert', '--no-edit', 'HEAD~1'], ['worktree', 'add', '-q', d + '/other', 'side'],
    ['diff', 'HEAD~3'], ['log', '-p', '--format=%s'], ['show', 'HEAD~2:top'], ['blame', 'top'], ['grep', 'top', 'HEAD~2'], ['archive', 'HEAD~2'], ['cat-file', '-p', 'HEAD~4:noise'], ['sparse-checkout', 'set', 'a'], ['read-tree', 'HEAD~1'], ['rebase', '-q', 'side']]
STEPS = ('rebase', 'worktree', 'stash', 'read-tree', 'sparse-checkout')
bad = []; n = collections.Counter(); end = time.time() + LONG
def tried(*a, cwd):
    p = subprocess.Popen([O, *a], cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    try: x, y = p.communicate(timeout=15); return subprocess.CompletedProcess(a, p.returncode, x, y)
    except subprocess.TimeoutExpired: os.killpg(p.pid, 9); p.communicate(); return subprocess.CompletedProcess(a, 98, b'', b'hung')
def attempt(w, a, how, needs):
    before = state(w); t = time.time(); x = tried(*a, cwd=w); took = time.time() - t; after = state(w); why = []; diff = [k for k in {**before, **after} if before.get(k) != after.get(k)]; left = [k for k in after if k.endswith('.lock') or '/tmp_' in k or k.endswith('.new')]
    # A conflict is an answer: it had all it needed.
    if x.returncode == 1 and a[0] in ('merge', 'cherry-pick', 'revert') and run('ls-files', '-u', cwd=w).stdout: n[how, 'conflict'] += 1; x.returncode = 0; return x, ()
    if x.returncode == 98: why.append(('hung', relay.hard, relay.left))
    if x.returncode == 97: why.append('handed over')
    if needs and x.returncode == 0: why.append('said that all is well')
    if x.returncode and not x.stderr.strip(): why.append('no message')
    if x.returncode and diff and a[0] not in STEPS: why.append(('changed', diff[:4]))
    if left: why.append(('left behind', left))
    if took > 20: why.append(('took', took))
    if x.returncode and run('fsck', '--connectivity-only', cwd=w).returncode not in (0,) and not needs: why.append('fsck')
    n[how, 'failed' if x.returncode else 'fine'] += 1; note = (' '.join(a), how, x.returncode, x.stderr.decode(errors='replace')[-400:])
    if why: bad.append((why, note))
    return x, note
wants = {}; said = collections.Counter()
for a in CASES:  # what each needs from the server, and that it works at all
    w = d + '/w'; shutil.rmtree(w, ignore_errors=True); shutil.rmtree(d + '/other', ignore_errors=True); shutil.copytree(near, w, symlinks=True); run('update-index', '-q', '--refresh', cwd=w); relay.left, relay.sent = None, 0; x = run(*a, exe=O, cwd=w); wants[tuple(a)] = relay.sent
    if x.returncode == 97: bad.append((['handed over with a good remote'], (' '.join(a), x.stderr[-200:])))
while time.time() < end:
    a = r.choice(CASES); size = wants[tuple(a)]; how = r.choice(['cut', 'cut', 'cut', 'reset', 'gone', 'lost']); w = d + '/w'; shutil.rmtree(w, ignore_errors=True); shutil.rmtree(d + '/other', ignore_errors=True); shutil.copytree(near, w, symlinks=True); run('update-index', '-q', '--refresh', cwd=w); hidden = []
    relay.left, relay.hard = None, how == 'reset'
    if how in ('cut', 'reset'): relay.left = r.choice([r.randrange(1, 400), r.randrange(1, max(2, size))])
    elif how == 'gone': relay.left = 0; relay.hard = r.random() < .5
    else:  # the remote no longer has the files of some commit
        for l in run('ls-tree', '-r', r.choice(['main~2', 'main~3', 'side']), cwd=s).stdout.split(b'\n')[:-1]:
            i = l.split()[2].decode(); q = f'{s}/.git/objects/{i[:2]}/{i[2:]}'
            if os.path.exists(q): os.rename(q, q + '.away'); hidden.append(q)
    needs = size > 0 and how in ('cut', 'reset', 'gone'); needs = needs and (relay.left or 0) < size * .97
    x, note = attempt(w, a, how, needs); [os.rename(q + '.away', q) for q in hidden]; relay.left = None
    if x.returncode: said[how, x.stderr.decode(errors='replace').strip().split('\n')[0][:110].replace(str(relay.port), 'PORT')] += 1
    # Nothing that came before may be in the way when it works again.
    if x.returncode and a[0] not in STEPS:
        y = run(*a, exe=O, cwd=w); n['again'] += 1
        if y.returncode and not (a[0] in ('merge', 'cherry-pick', 'revert') and y.returncode == 1): bad.append((['still fails'], note, y.returncode, y.stderr[-300:]))
p.kill()
if os.environ.get('SAID'): [print(v, k) for k, v in said.most_common(30)]
for k, v in collections.Counter(str(b[0])[:90] for b in bad).most_common(10): print(v, k)
for b in bad[:int(os.environ.get('SHOW', 4))]: print('BAD', str(b)[:900])
print(f'cut: {sum(v for k, v in n.items() if k != "again")} commands with a failing remote, {len(bad)} bad; {dict(n)}'); shutil.rmtree(d); sys.exit(bool(bad))
