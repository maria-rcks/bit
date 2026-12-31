"""worktree add: ours against git. Files, the worktree's own folder, index, refs, reflogs, output."""
import concurrent.futures as cf, itertools, os, shutil, subprocess, tempfile
home = os.path.expanduser('~'); R = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/dist/git'); d = tempfile.mkdtemp(prefix='wtree-', dir='/dev/shm'); hand = d + '/handoff'; open(hand, 'w').close()
env = {'PATH': os.environ['PATH'], 'HOME': d, 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_ORIGINAL': os.path.dirname(os.path.abspath(__file__)) + '/original.sh', 'HANDOFF': hand, **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'), ('DATE', '1700000000 +0000'))}}
def git(*a, cwd, exe=R, more={}): r = subprocess.run([exe, *a], cwd=cwd, env={**env, **more}, capture_output=True, text=True, stdin=subprocess.DEVNULL); return r.returncode, r.stdout, r.stderr
def put(p, t): os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', newline='').write(t)
def make(w, odd):
    git('init', '-q', '-b', 'main', w, cwd=d)
    if odd == 'no commit': return
    for c in range(3):
        for i in range(12): put(f'{w}/k{i % 3}/f{i}', f'{c if i % 4 == 0 else 0} {i}\n')
        if c == 1: os.symlink('k0/f0', w + '/link'); put(w + '/run', '#!/bin/sh\n'); os.chmod(w + '/run', 0o755)
        if odd == 'filter' and c == 1: put(w + '/.gitattributes', 'f3 filter=up\n'); git('config', 'filter.up.smudge', 'tr a-z A-Z', cwd=w)
        if odd == 'crlf' and c == 1: put(w + '/.gitattributes', '* text=auto eol=lf\n*.bat text eol=crlf\n'); put(w + '/x.bat', 'a\nb\n')
        git('add', '-A', cwd=w)
        if odd == 'submodule' and c == 1: git('update-index', '--add', '--cacheinfo', '160000,' + git('rev-parse', 'HEAD', cwd=w)[1].strip() + ',sub', cwd=w)
        git('commit', '-qm', f'c{c}', cwd=w); git('tag', f't{c}', cwd=w)
    git('branch', 'old', 't0', cwd=w); git('branch', 'side', 't1', cwd=w); git('update-ref', 'refs/remotes/origin/far', 't1', cwd=w); git('config', 'remote.origin.url', 'x', cwd=w); git('config', 'remote.origin.fetch', '+refs/heads/*:refs/remotes/origin/*', cwd=w)
    if odd == 'packed': git('gc', '-q', cwd=w)
    if odd == 'hook': put(w + '/.git/hooks/post-checkout', '#!/bin/sh\necho "$@" $(pwd) >&2\n'); os.chmod(w + '/.git/hooks/post-checkout', 0o755)
    if odd == 'relative hooks': git('config', 'core.hooksPath', '.hooks', cwd=w)
    if odd == 'worktree config': git('config', 'extensions.worktreeConfig', 'true', cwd=w); git('config', '--worktree', 'user.name', 'mine', cwd=w)
    if odd == 'sparse': git('sparse-checkout', 'set', 'k0', cwd=w)
    os.makedirs(w + '/../full'); put(w + '/../full/x', 'x'); os.makedirs(w + '/../empty'); put(w + '/../file', 'x'); os.symlink('empty', w + '/../way'); git('worktree', 'add', '-q', '../taken', 'side', cwd=w)
CALLS = [c.split() for c in '''-b new ../wt|-b new ../wt old|-b new ../wt t1|-B side2 ../wt HEAD~1|-B old ../wt|../wt old|../wt|../wt side|-f ../wt side|../wt main|--detach ../wt|--detach ../wt t0|-d ../wt side|../wt t1|../wt HEAD~2|../far|-q -b new ../wt|--quiet ../wt old|-b old ../wt|-b new ../full|-b new ../empty|-b new ../file|-b new ../way|-b new ../way/in|-b new ../deep/er/wt|-b bad..name ../wt|../wt nothing|-b new ../wt --no-track origin/far|-b new ../wt origin/far|--no-checkout ../wt old|--lock -b new ../wt|--orphan ../wt|-b new|-b new inside/wt|../wt old extra|--checkout -b new ../wt|-b new ../taken|-b new ABS/wt'''.replace('\n', '|').split('|')]
def snap(top):
    out = {}; w = top + '/m'; say = lambda t: t.replace(top, 'T')
    for p, ds, fs in os.walk(top):
        if p.endswith('/objects'): ds.clear(); continue
        for f in fs + [x for x in ds if os.path.islink(f'{p}/{x}')]:
            q = f'{p}/{f}'
            if f == 'index': out[say(q)] = [l for l in git('ls-files', '-s', '-v', cwd=p, more={'GIT_INDEX_FILE': q, 'GIT_DIR': p})[1].splitlines()]; continue
            out[say(q)] = 'link ' + os.readlink(q) if os.path.islink(q) else (oct(os.stat(q).st_mode), say(open(q, errors='replace').read()))
        for x in ds: out.setdefault(say(f'{p}/{x}') + '/', oct(os.stat(f'{p}/{x}').st_mode))
    out['list'] = say(git('worktree', 'list', '--porcelain', cwd=w)[1]); out['fsck'] = git('fsck', '--no-dangling', cwd=w)[0]
    for line in out['list'].splitlines():
        if line.startswith('worktree '): t = line[9:].replace('T', top, 1); out['status ' + line] = git('status', '--porcelain', cwd=t) if os.path.isdir(t) else 'gone'
    return out
def beside():
    """The commands of every day in a worktree of a bare repository, one after the other, and a branch that another worktree is on."""
    top = [f'{d}/bare-{n}' for n in 'ro']; n = bad = 0
    for t in top:
        os.makedirs(t); make(t + '/src/m', 'plain'); git('clone', '-q', '--bare', 'src/m', 'b.git', cwd=t); git('-C', 'b.git', 'worktree', 'add', '-q', '../w', '-b', 'topic', cwd=t); put(t + '/w/k0/f0', 'mine\n'); put(t + '/w/new', 'n\n')
    CALLS = """w status|w status -sb|w log --oneline --graph --all|w diff|w branch -a|w worktree list|b.git worktree list|w worktree list --porcelain|w rev-parse --show-toplevel --git-dir --git-common-dir --is-bare-repository --is-inside-work-tree
        w config core.bare|w config --list --local|w add k0|w commit -m two|w commit -am three --allow-empty|w commit --amend --no-edit|w stash -u|w stash list|w switch -c more|w switch topic|w switch main|w merge --no-edit topic|w rebase old|w cherry-pick topic|w reset --hard HEAD~1
        w reflog -3|w tag v1|w tag -am x v2|w fetch|w fetch origin main:refs/remotes/origin/main|w pull --no-rebase --no-edit origin main|w push origin topic|w branch -vv|w clean -nd|w grep mine|w blame k0/f0|w show --stat|w describe --tags|w worktree add -b second ../w2
        b.git worktree add -b third ../w3|w2 status|w2 worktree remove ../w3|b.git worktree remove ../w2|b.git branch -D second|b.git log --oneline -2|b.git branch|w switch topic|b.git worktree add ../m main|m branch -vv|w branch -vv|b.git branch -vv|w checkout main|w branch -D main
        w branch -f main HEAD|w fetch ../b.git old:main|w branch -m main other|w branch -m own|m branch -m again|b.git branch -m own last|w branch -m last|w worktree remove --force ../m|w fetch ../b.git old:again|w branch -m old older|w branch -D older|w rm -q k1/f1|w mv k1/f4 k1/f5x|w restore --staged k1|w fsck --lost-found|w gc -q|w fsck|w worktree prune""".replace('\n', '|').split('|')
    for c in CALLS:
        at, *a = c.split(); got = []; n += 1
        for t, exe in zip(top, (R, O)):
            r = git(*a, cwd=f'{t}/{at}', exe=exe); s = snap_of(t); got.append(((r[0], r[1].replace(t, 'T'), r[2].replace(t, 'T')), s))
        if got[0] != got[1]:
            bad += 1; x, y = got[0][1], got[1][1]; print(f'DIFF beside a bare repository, {c}: said {got[0][0]} / {got[1][0]}', str([(q, x.get(q), y.get(q)) for q in {**x, **y} if x.get(q) != y.get(q)][:3])[:900])
            shutil.rmtree(top[1]); shutil.copytree(top[0], top[1], symlinks=True)
            for p in [f'{top[1]}/{q}/.git' for q in ('w', 'w2', 'w3', 'm')] + [f'{p}/gitdir' for p, _, fs in os.walk(top[1] + '/b.git/worktrees') if 'gitdir' in fs]: os.path.exists(p) and put(p, open(p).read().replace(top[0], top[1]))
            put(top[1] + '/b.git/config', open(top[1] + '/b.git/config').read().replace(top[0], top[1]))
    return n, bad
def snap_of(t):
    out = {}
    for p, ds, fs in os.walk(t + '/b.git'):
        ds[:] = [x for x in ds if x not in ('objects', 'hooks', 'info')]
        for f in fs:
            if f not in ('index', 'FETCH_HEAD', 'COMMIT_EDITMSG', 'gc.last', 'gc.log'): out[f'{p}/{f}'.replace(t, 'T')] = open(f'{p}/{f}', errors='replace').read().replace(t, 'T')
    for w in ('w', 'w2', 'm'): out['status ' + w] = git('status', '--porcelain', '--branch', cwd=f'{t}/{w}') if os.path.isdir(f'{t}/{w}') else 'gone'
    return out
def case(x):
    k, (odd, a, sub) = x; got = []
    for n, exe in (('r', R), ('o', O)):
        top = f'{d}/{k}/{n}'; os.makedirs(top); make(top + '/m', odd); r = git('worktree', 'add', *[z.replace('ABS', top) for z in a], cwd=top + ('/m/k0' if sub else '/m'), exe=exe); got.append(((r[0], r[1].replace(top, 'T'), r[2].replace(top, 'T')), snap(top)))
    shutil.rmtree(f'{d}/{k}')
    if got[0] == got[1]: return None
    a_, b_ = got[0][1], got[1][1]; return f'DIFF {odd}, worktree add {" ".join(a)}{" from k0" if sub else ""}: said {got[0][0]} / {got[1][0]} ' + str([(q, a_.get(q), b_.get(q)) for q in {**a_, **b_} if a_.get(q) != b_.get(q)][:4])
if __name__ == '__main__':
    todo = [('plain', a, s) for a in CALLS for s in (0, 1)] + [(o, a, 0) for o in ('packed', 'filter', 'crlf', 'submodule', 'hook', 'relative hooks', 'worktree config', 'sparse', 'no commit') for a in (CALLS[0], CALLS[5], CALLS[11], CALLS[16])]
    with cf.ThreadPoolExecutor(14) as pool: bad = [b for b in pool.map(case, enumerate(todo)) if b]
    calls, wrong = beside()
    print('\n'.join(b[:1000] for b in bad[:int(os.environ.get('SHOW', 8))])); print(f'same: {len(todo)} worktrees, {len(bad)} differences, and {calls} calls beside a bare repository, {wrong} differences; {len(open(hand).read().splitlines())} calls of the original'); shutil.rmtree(d)
