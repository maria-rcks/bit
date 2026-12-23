"""numbers.py [RUNS] [--row TEXT] [--rival NAME=PATH...]: the everyday commands on a made-up project of 20,000 files, each program in turn.
Prints median milliseconds and peak memory. Every program has to leave the same tree, index and output as git, or its row says so.
GIT names git 2.47.3, BIT the program to test, --rival others that take git's arguments."""
import argparse, os, random, shutil, statistics as st, subprocess, sys, tempfile, time
P = argparse.ArgumentParser(); P.add_argument('runs', nargs='?', type=int, default=11); P.add_argument('--row', default=''); P.add_argument('--rival', action='append', default=[]); A = P.parse_args()
G = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); B = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/dist/git')
T = tempfile.mkdtemp(prefix='numbers-', dir='/dev/shm'); R = T + '/r'; F = 'src/part3/d3/file-name-1.ts'
E = {'PATH': '/usr/bin:/bin', 'HOME': T, 'LANG': 'C.UTF-8', 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_ORIGINAL': G, **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@example.com'))}}
def g(*a, cwd=R): return subprocess.run([G, *a], cwd=cwd, env=E, check=True, capture_output=True).stdout
r = random.Random(1); os.mkdir(R); g('init', '-q', '-b', 'main')
for k, v in (('gc.auto', '0'), ('maintenance.auto', 'false')): g('config', k, v)
for i in range(400):
    os.makedirs(f'{R}/src/part{i % 20}/d{i}')
    for j in range(50): open(f'{R}/src/part{i % 20}/d{i}/file-name-{j}.ts', 'w').write(f'// {i} {j}\n' + ''.join(f'const v{r.randrange(9**6)} = {r.random()};\n' for _ in range(r.randrange(5, 90))))
g('add', '-A'); g('commit', '-qm', 'one')
for n in range(300): open(R + f'/src/part{n % 20}/d{n}/file-name-7.ts', 'a').write(f'// {n}\n'); g('commit', '-qam', f'change {n}')
g('branch', 'few', 'HEAD~58'); g('checkout', '-q', '-b', 'many')
for i in range(400):
    for j in range(10): p = f'{R}/src/part{i % 20}/d{i}/file-name-{j}.ts'; s = open(p).read(); open(p, 'w').write('// many\n' + s)
g('commit', '-qam', 'many'); g('checkout', '-q', 'main'); g('repack', '-adq'); g('commit-graph', 'write', '--reachable'); time.sleep(1.1); g('status')
def touch(): open(R + '/' + F, 'a').write('// x\n')
def fresh():
    shutil.rmtree(T + '/n', ignore_errors=True); shutil.copytree(R, T + '/n', ignore=shutil.ignore_patterns('.git')); g('init', '-q', T + '/n', cwd=T)
nothing = lambda: None; back = lambda: g('checkout', '-qf', 'main')
def undo(): g('reset', '-q', '--hard', 'main@{1}') if g('rev-parse', 'main') != START else None
START = g('rev-parse', 'main')
# name, what to prepare, the command, how to undo it, where
ROWS = [('status --short', nothing, ['status', '--short'], nothing, R), ('diff, one file changed', touch, ['diff'], back, R), ('log --oneline -20', nothing, ['log', '--oneline', '-20'], nothing, R), ('show HEAD', nothing, ['show', 'HEAD'], nothing, R),
        ('grep -n -w WORD', nothing, ['grep', '-n', '-w', 'v1234'], nothing, R), ('diff HEAD~50 HEAD', nothing, ['diff', 'HEAD~50', 'HEAD'], nothing, R), ('ls-files', nothing, ['ls-files'], nothing, R),
        ('add -A, 20,000 new files', fresh, ['add', '-A'], nothing, T + '/n'), ('add -A, one file changed', touch, ['add', '-A'], back, R), ('commit -am, one file', touch, ['commit', '-qam', 'x'], undo, R), ('switch, 4,000 files differ', back, ['switch', '-q', 'many'], back, R),
        ('switch, 58 files differ', back, ['switch', '-q', 'few'], back, R), ('restore, one file', touch, ['restore', F], back, R), ('reset --hard, one file', touch, ['reset', '-q', '--hard'], back, R)]
tools = {'git': G, 'bit': B, **dict(x.split('=', 1) for x in A.rival)}
print(f'{"":30}' + ''.join(f'{k:>20}' for k in tools), ' median ms, MB; * handed over')
open(T + '/orig', 'w').write(f'#!/bin/sh\necho x >> {T}/handed\nexec {G} "$@"\n'); os.chmod(T + '/orig', 0o755)
for name, prep, cmd, after, where in ROWS:
    if A.row not in name: continue
    ms = {k: [] for k in tools}; mem = {}; out = {}
    for n in range(A.runs):
        for k in (list(tools) if n % 2 == 0 else list(tools)[::-1]):
            prep(); w = ['/usr/bin/time', '-f', '%M', '-o', T + '/mem'] if n == A.runs - 1 else []; s = time.perf_counter()
            p = subprocess.run([*w, tools[k], *cmd], cwd=where, env=E, stdout=subprocess.PIPE, stderr=subprocess.STDOUT); took = 1000 * (time.perf_counter() - s); code, text = p.returncode, p.stdout
            if w: mem[k] = int(open(T + '/mem').read().split()[-1])
            else: ms[k].append(took)
            state = (code, text if 'HEAD' in cmd or cmd[0] in ('status', 'log', 'grep', 'ls-files', 'diff') else b'', g('write-tree', cwd=where) if cmd[0] != 'commit' else g('rev-parse', 'HEAD^{tree}'), g('status', '--short', cwd=where)); out.setdefault(k, state)
            if cmd[0] == 'commit' and where == R: g('reset', '-q', '--hard', START.decode().strip())
            else: after()
    prep(); subprocess.run([B, *cmd], cwd=where, env={**E, 'BLOOD_GIT_ORIGINAL': T + '/orig'}, capture_output=True); handed = os.path.exists(T + '/handed')
    if handed: os.unlink(T + '/handed')
    g('checkout', '-qf', 'main'); g('reset', '-q', '--hard', START.decode().strip())
    print(f'{name:30}' + ''.join(f'{st.median(ms[k]):10.2f}{"*" if k == "bit" and handed else " "}{mem[k] / 1024:8.1f}' + ('' if out[k] == out['git'] or cmd[0] == 'commit' and out[k][2:] == out['git'][2:] else '!') for k in tools), flush=True)
shutil.rmtree(T)
