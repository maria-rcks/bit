"""init: ours against git, every file with its content and mode, and the words. Then on a machine without any
other git: init, add, commit, log, status, branch and switch have to work with ours alone."""
import os, shutil, subprocess, sys, tempfile
home = os.path.expanduser('~'); R = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/dist/git'); d = tempfile.mkdtemp(prefix='init-', dir='/dev/shm'); bad = []; n = 0
base = {'PATH': os.environ['PATH'], 'HOME': d + '/home', 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_ORIGINAL': R}
def run(exe, *a, cwd, env={}, mask=0o022): r = subprocess.run([exe, *a], cwd=cwd, env={**base, **env}, capture_output=True, text=True, stdin=subprocess.DEVNULL, preexec_fn=lambda: os.umask(mask)); return r.returncode, r.stdout, r.stderr
def tree(t):
    out = {}
    for p, ds, fs in os.walk(t):
        for x in ds + fs: q = f'{p}/{x}'; s = os.lstat(q); out[q[len(t):]] = (oct(s.st_mode), os.readlink(q) if os.path.islink(q) else open(q, errors='replace').read().replace(t, 'T') if os.path.isfile(q) else '')
    return out
def config(t): os.makedirs(d + '/home', exist_ok=True); open(d + '/home/.gitconfig', 'w').write(t)
FORMS = [f.split(' ') for f in '''init|init -q ../beside|init new/../there|init ./new/|init -q link/n|init link/../m|init -b x there|init -q|init new|init -q new|init --quiet new|init -b main|init -q -b main new|init --initial-branch=trunk|init --initial-branch trunk new|init -b a/b new|init -b bad..name|init -b -x|init --bare|init -q --bare new|init --bare new.git|init a/b/c|init .|init ./x|init ../up|init there|init there/|init file|init file/x|init link|init -q new extra|init --shared|init --template= new|init --object-format=sha256 new|init --separate-git-dir=sep new|init ABS/new|init -q done|init --bare full|init new --bare|init -h|init sp\\ ace|init é|init -q done -b x|init done/|init -q done/.git|init bareish|init odd|init sparse|init linked'''.replace('\\ ', '\x00').split('|')]
def prepare(w):
    os.makedirs(w + '/there'); os.makedirs(w + '/full'); open(w + '/full/x', 'w').write('x'); open(w + '/file', 'w').write('x'); os.symlink('there', w + '/link'); os.makedirs(w + '/tpl/hooks'); open(w + '/tpl/hooks/run', 'w').write('#!/bin/sh\n'); os.chmod(w + '/tpl/hooks/run', 0o755); open(w + '/tpl/note', 'w').write('n'); run(R, 'init', '-q', 'done', cwd=w)
    # One with settings of its own, one in unusual spelling, and one with parts missing.
    for x in ('bareish', 'odd', 'sparse'): shutil.copytree(w + '/done', f'{w}/{x}')
    open(w + '/bareish/.git/config', 'a').write('\tabbrev = 9\n[user]\n\tname = x\n'); odd = w + '/odd/.git/config'; c = open(odd).read() if os.path.exists(odd) else ''; open(odd, 'w').write(c.replace('filemode = true', 'fileMode=false'))
    [shutil.rmtree(w + '/sparse/.git/' + x, ignore_errors=True) for x in ('hooks', 'refs/tags', 'objects/pack')]; os.path.exists(w + '/sparse/.git/description') and os.unlink(w + '/sparse/.git/description'); os.symlink('done/.git', w + '/linked')
CONFIGS = ['', '[init]\n\tdefaultBranch = main\n', '[init]\n\tdefaultBranch = bad..x\n', '[core]\n\tlogAllRefUpdates = always\n', '[core]\n\tsharedRepository = group\n', '[user]\n\tname = x\n[alias]\n\ta = b\n', '[init]\n\ttemplateDir = /nowhere\n']
ENVS = [{}, {'GIT_TEMPLATE_DIR': 'TPL'}, {'GIT_TEMPLATE_DIR': ''}, {'GIT_TEMPLATE_DIR': '/nowhere'}, {'GIT_DIR': 'other'}, {'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'init.defaultBranch', 'GIT_CONFIG_VALUE_0': 'env'}]
todo = [(f, '', {}, m) for f in FORMS for m in (0o022, 0o002, 0o077)] + [(f, c, {}, 0o022) for c in CONFIGS for f in FORMS[:5] + FORMS[12:15]] + [(f, '', e, 0o022) for e in ENVS for f in FORMS[:5] + FORMS[12:15]]
for form, conf, env, mask in todo:
    config(conf); got = []; n += 1
    for exe in (R, O):
        w = f'{d}/{"r" if exe == R else "o"}/w'; shutil.rmtree(os.path.dirname(w), ignore_errors=True); os.makedirs(w); prepare(w)
        r = run(exe, *[x.replace('\x00', ' ').replace('ABS', w) for x in form], cwd=w, env={k: v.replace('TPL', w + '/tpl') for k, v in env.items()}, mask=mask); got.append((r[0], r[1].replace(w, 'W').replace(os.path.dirname(w), 'UP'), r[2].replace(w, 'W'), tree(os.path.dirname(w))))
    if got[0] != got[1]: a, b = got[0][3], got[1][3]; bad.append(f'DIFF {" ".join(form)} {conf!r} {env} {mask:o}: {got[0][:3]} / {got[1][:3]} ' + str([(k, a.get(k), b.get(k)) for k in {**a, **b} if a.get(k) != b.get(k)][:5]))
# No other git anywhere: BLOOD_GIT_ORIGINAL names nothing, and the usual places are hidden by a mount.
if '--alone' in sys.argv:
    config('[user]\n\tname = A\n\temail = a@b\n[init]\n\tdefaultBranch = main\n[core]\n\teditor = echo typed >\n'); w = d + '/alone'; os.makedirs(w)
    def ours(*a, cwd=w, want=0):
        hide = 'for f in /usr/bin/git /bin/git /usr/local/bin/git; do [ -e $f ] && mount --bind /dev/null $f; done; cd "$3"; exec setpriv --reuid "$0" --regid "$0" --clear-groups env -i HOME="$1" GIT_CONFIG_NOSYSTEM=1 "$2" "${@:4}"'
        r = subprocess.run(['sudo', 'unshare', '-m', 'bash', '-c', hide, str(os.getuid()), d + '/home', O, cwd, *a], capture_output=True, text=True, stdin=subprocess.DEVNULL)
        if r.returncode != want: bad.append(f'ALONE {" ".join(a)}: {r.returncode} {r.stdout[-200:]} {r.stderr[-300:]}')
        return r
    for step in (['init'], 'a', ['status'], ['status', '--short'], ['add', '-A'], ['commit', '-m', 'one'], ['log'], ['log', '--oneline'], ['show'], 'b', ['diff'], ['commit', '-am', 'two'], ['switch', '-c', 'side'], ['checkout', '-b', 'more'], ['branch'], ['branch', '--show-current'], 'c', ['add', '.'], ['commit', '-qm', 'three'], ['commit', '--amend', '--no-edit'], ['switch', 'main'], ['checkout', 'more'], ['restore', 'a'], ['reset', '--hard', 'HEAD~1'], ['!commit', '-m', 'nothing'], 'd', ['add', 'd'], ['commit'], 'b', ['commit', '-a'], ['!commit', '-a'], ['rev-parse', 'HEAD'], ['config', 'user.name'], ['init'], ['tag', 'v1'], ['merge', 'main'], ['stash'], ['branch', '-d', 'side']):
        if isinstance(step, str): open(f'{w}/{step}', 'w').write(step * 3 + '\n'); step == 'b' and open(w + '/a', 'a').write('more\n'); continue
        ours(step[0].lstrip('!'), *step[1:], want=int(step[0][0] == '!'))
    f = run(R, 'fsck', '--strict', cwd=w); n += 1
    # A bare system: no home, nobody's name, and no /proc, where a program can't tell its own file and once started itself forever.
    def bare(env, before, *a, want, says=b''):
        global n
        n += 1; line = before + 'for f in /usr/bin/git /bin/git; do [ -e $f ] && mount --bind "$0" $f; done; cd "$1"; exec setpriv --reuid "$2" --regid "$2" --clear-groups env -i ' + env + ' timeout 10 /usr/bin/git "${@:3}"'
        r = subprocess.run(['sudo', 'unshare', '-m', 'bash', '-c', line, O, d + '/bare', str(os.getuid()), *a], capture_output=True, stdin=subprocess.DEVNULL)
        if r.returncode != want or says not in r.stderr: bad.append(f'BARE [{env}] {before[:12]} {" ".join(a)}: {r.returncode} {r.stdout[-200:]} {r.stderr[-300:]}')
    os.makedirs(d + '/bare/r'); name = 'GIT_AUTHOR_NAME=a GIT_AUTHOR_EMAIL=a@b GIT_COMMITTER_NAME=a GIT_COMMITTER_EMAIL=a@b'
    bare('', '', 'init', '-q', 'r', want=0); open(d + '/bare/r/a', 'w').write('1\n'); bare('', '', '-C', 'r', 'add', 'a', want=0); bare('', '', '-C', 'r', 'commit', '-qm', 'x', want=128, says=b'Please tell me who you are')
    bare(name, '', '-C', 'r', 'commit', '-qm', 'x', want=0); bare('', '', '-C', 'r', 'log', want=0); bare('', '', '-C', 'r', 'status', want=0); bare(name, '', '-C', 'r', 'commit', '--allow-empty', '-qm', 'y', want=0)
    bare('', 'umount -l /proc; ', 'init', '-q', 'p', want=0); bare('', 'umount -l /proc; ', '-C', 'r', 'frob', want=127)
    # A copy of us in one of the usual places has another identity than we do. The two once started each other forever.
    copy = 'mount -t tmpfs t /usr/local/bin; cp "$0" /usr/local/bin/git; '
    bare('BLOOD_TOOLS_OFF=1', copy, 'frob', want=127, says=b'original git was not found'); bare('BLOOD_TOOLS_OFF=1 BLOOD_GIT_ORIGINAL=/usr/local/bin/git', copy, 'frob', want=127, says=b'original git was not found')
    # The same with everything handed over, and with a named original that is ourselves. There the environment can be read, but not which file we are.
    bare('BLOOD_TOOLS_OFF=1', 'umount -l /proc; ', 'frob', want=127); fake = 'mount -t tmpfs t /proc; mkdir /proc/self; printf "BLOOD_TOOLS_OFF=1\\0BLOOD_GIT_ORIGINAL=/usr/bin/git\\0" > /proc/self/environ; '
    bare('BLOOD_TOOLS_OFF=1 BLOOD_GIT_ORIGINAL=/usr/bin/git', fake, 'frob', want=127, says=b'original git was not found'); bare('BLOOD_TOOLS_OFF=1 BLOOD_GIT_ORIGINAL=/usr/bin/git', '', 'frob', want=127)
    if f[0]: bad.append(f'FSCK {f}')
print('\n'.join(b[:700] for b in bad[:int(os.environ.get('SHOW', 12))])); print(f'same: {n} ways to start a repository, {len(bad)} differences'); subprocess.run(['rm', '-r', d])
