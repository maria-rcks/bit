"""steps.py BIN [NAME...]: lists of commands, one after the other, in two equal repositories, one with git and one with ours and no other git.
After each step the output, the exit code, the refs, their logs and the files have to be the same. A line with `!` in front only prepares."""
import os, re, shutil, subprocess, sys, tempfile
BIN = os.path.abspath(sys.argv[1]); GIT = os.environ.get('GIT', '/usr/bin/git'); D = tempfile.mkdtemp(prefix='steps-')
E = {'PATH': '/usr/bin:/bin', 'HOME': D, 'LANG': 'C.UTF-8', 'GIT_CONFIG_NOSYSTEM': '1', **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@a'), ('DATE', '1700000000 +0000'))}}
LISTS = {}
for name, text in re.findall(r'^== (\w+)\n(.*?)(?=^== |\Z)', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'steps.txt')).read(), re.M | re.S): LISTS[name] = text.splitlines()
def shell(line, d, git, env): return subprocess.run(['bash', '-c', f'git() {{ {git} "$@"; }}; export -f git; {line}'], cwd=d, env={**E, 'REAL': GIT, **env}, capture_output=True, timeout=60)
def state(d):
    if not os.path.isdir(d + '/.git'): return []
    g = lambda *a: subprocess.run([GIT, *a], cwd=d, env={**E, 'GIT_NO_REPLACE_OBJECTS': '1'}, capture_output=True).stdout
    return [flat(x) if isinstance(x, bytes) else x for x in [g('for-each-ref'), open(d + '/.git/HEAD').read(), g('status', '-s'), g('reflog', '--all', '--format=%gd %gs'), flat(g('config', '-l', '--local')), g('submodule', 'status') if os.path.exists(d + '/.gitmodules') else b'', g('ls-files', '-s'), sorted(x for x in os.listdir(d + '/.git') if x not in ('index', 'gc.last')), sorted(os.listdir(d))]]
# Where either repository is makes no difference.
flat = lambda t: re.sub(re.escape(D).encode() + rb'/\w+/[go]\b', b'@', t)
bad = n = 0
open(D + '/.gitconfig', 'w').write('[protocol "file"]\n\tallow = always\n[init]\n\tdefaultBranch = main\n[gc]\n\tauto = 0\n')
for name in sys.argv[2:] or LISTS:
    g, o = (f'{D}/{name}/{x}/r' for x in 'go'); [os.makedirs(x) for x in (g, o)]
    for line in LISTS[name]:
        if not line: continue
        if line[0] == '!': [shell(line[1:], x, GIT, {}) for x in (g, o)]; continue
        n += 1; a = shell(line, g, GIT, {}); b = shell(line, o, BIN, {'BLOOD_GIT_ORIGINAL': '/bin/false', 'BLOOD_GIT_SLOW': '1'}); s, t = state(g), state(o)
        # How a command is used is told in our own words.
        said = lambda x, d: (x.returncode, flat(x.stdout), flat(x.stderr.split(b'usage: ')[0]))
        x, y = said(a, g), said(b, o)
        if (x, s) == (y, t): continue
        bad += 1; print(f'DIFF {name}: {line}\n   git  {x}\n   ours {y}'); [print('   ', p, '|', q) for p, q in zip(s, t) if p != q]
        if s != t: shutil.rmtree(o); shutil.copytree(g, o, symlinks=True)
shutil.rmtree(D); print(f'steps: {n}, {bad} differ')
