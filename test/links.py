"""Refs that are symbolic links, as old repositories and `core.preferSymlinkRefs` have them: `HEAD` of the main
working tree, `HEAD` of a linked one, and a branch. Every command that writes `HEAD`, by git and by ours."""
import concurrent.futures as cf, os, shutil, subprocess, tempfile
home = os.path.expanduser('~'); R = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/dist/git'); d = tempfile.mkdtemp(prefix='links-', dir='/dev/shm'); hand = d + '/handoff'; open(hand, 'w').close()
env = {'PATH': os.environ['PATH'], 'HOME': d, 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_EDITOR': 'true', 'BLOOD_GIT_ORIGINAL': os.path.dirname(os.path.abspath(__file__)) + '/original.sh', 'HANDOFF': hand, **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'), ('DATE', '1700000000 +0000'))}}
def git(*a, cwd, exe=R): r = subprocess.run([exe, *a], cwd=cwd, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL); return r.returncode, r.stdout, r.stderr
def make(w, where):
    git('init', '-q', '-b', 'main', w, cwd=d)
    for i in range(3): open(w + '/f', 'w').write(str(i)); open(f'{w}/g{i}', 'w').write('g'); git('add', '-A', cwd=w); git('commit', '-qm', f'c{i}', cwd=w); git('tag', f't{i}', cwd=w)
    git('branch', 'other', 't1', cwd=w); git('branch', 'gone', 't0', cwd=w); git('worktree', 'add', '-q', '-b', 'tree', w + '/../' + os.path.basename(w) + '-tree', cwd=w); git('symbolic-ref', 'refs/heads/sym', 'refs/heads/other', cwd=w)
    link = {'HEAD': ('refs/heads/main', '.git/HEAD'), 'tree': ('refs/heads/tree', f'.git/worktrees/{os.path.basename(w)}-tree/HEAD'), 'branch': ('other', '.git/refs/heads/sym'), 'on branch': ('other', '.git/refs/heads/sym')}[where]
    os.unlink(f'{w}/{link[1]}'); os.symlink(link[0], f'{w}/{link[1]}')
    if where == 'on branch': open(w + '/.git/HEAD', 'w').write('ref: refs/heads/sym\n'); git('reset', '-q', '--hard', cwd=w)
    here = w + '-tree' if where == 'tree' else w; open(here + '/new', 'w').write('new'); git('add', 'new', cwd=here); return here
COMMANDS = [l.split() for l in '''update-ref HEAD t0|update-ref HEAD t0 t2|update-ref HEAD t0 t1|update-ref -d HEAD|update-ref -d HEAD t2|update-ref --no-deref HEAD t0|update-ref --no-deref -d HEAD|update-ref -m why HEAD t0|update-ref refs/heads/main t0|update-ref refs/heads/tree t0|update-ref -d refs/heads/main
update-ref refs/heads/sym t0|update-ref -d refs/heads/sym|update-ref --no-deref refs/heads/sym t0|update-ref --no-deref -d refs/heads/sym|update-ref refs/heads/other t2|update-ref -d refs/heads/other|update-ref --create-reflog refs/x/y t0
commit -qm x|commit -m x|commit -qam x|commit -q --amend --no-edit|commit -qm x --allow-empty|commit -qm x -- new|checkout other|checkout -q t0|checkout --detach|checkout --detach t1|checkout -b fresh|checkout -q -b fresh t0|checkout -B other|checkout -f gone|checkout main|checkout tree|checkout sym|checkout -- f|switch other|switch gone|switch -c fresh|switch -C gone t1|switch --detach t0|switch -|switch tree|switch main|switch sym
restore --staged new|restore --source t0 f|reset -q --hard t0|reset --soft t1|reset|symbolic-ref HEAD|symbolic-ref HEAD refs/heads/other|symbolic-ref -d HEAD|symbolic-ref refs/heads/sym refs/heads/main|branch -m renamed|branch -D gone|branch -D sym|branch -f gone t2|rev-parse HEAD|rev-parse --abbrev-ref HEAD|status --short --branch|log -1 --oneline|write-tree|commit-tree HEAD^{tree} -p HEAD -m x|read-tree HEAD|add -A'''.replace('\n', '|').split('|')]
def snap(w):
    out = {'refs': git('for-each-ref', cwd=w), 'trees': git('worktree', 'list', '--porcelain', cwd=w)[1].replace(w, 'W')}
    for t in (w, w + '-tree'): out['index ' + t[len(w):]] = str(git('ls-files', '-s', cwd=t)).replace(w, 'W'); out['files ' + t[len(w):]] = sorted((f, open(f'{t}/{f}').read()) for f in os.listdir(t) if os.path.isfile(f'{t}/{f}') and f != '.git')
    for p, ds, fs in os.walk(w + '/.git'):
        if 'objects' in ds: ds.remove('objects')
        for f in fs + [x for x in ds if os.path.islink(f'{p}/{x}')]:
            q = f'{p}/{f}'; n = q[len(w):]
            if '/hooks/' in n or f in ('index', 'gitdir', 'description', 'COMMIT_EDITMSG'): continue
            out[n] = 'link ' + os.readlink(q) if os.path.islink(q) else open(q, errors='replace').read().replace(w, 'W')
    return out
def case(x):
    k, (where, a) = x; got = []
    for n, exe in (('r', R), ('o', O)): os.makedirs(f'{d}/{k}{n}'); w = f'{d}/{k}{n}/m'; here = make(w, where); r = git(*a, cwd=here, exe=exe); got.append(((r[0], r[1].replace(w, 'W'), r[2].replace(w, 'W')), snap(w))); shutil.rmtree(f'{d}/{k}{n}')
    if got[0] == got[1]: return None
    return f'DIFF link at {where}, {" ".join(a)}: said {got[0][0]} / {got[1][0]} ' + str([(k, got[0][1].get(k), got[1][1].get(k)) for k in {**got[0][1], **got[1][1]} if got[0][1].get(k) != got[1][1].get(k)])
if __name__ == '__main__':
    todo = [(w, a) for w in ('HEAD', 'tree', 'branch', 'on branch') for a in COMMANDS]
    with cf.ThreadPoolExecutor(14) as pool: bad = [b for b in pool.map(case, enumerate(todo)) if b]
    print('\n'.join(b[:800] for b in bad[:int(os.environ.get('SHOW', 12))])); print(f'same: {len(todo)} calls with links for refs, {len(bad)} differences; {len(open(hand).read().splitlines())} handed to the original'); shutil.rmtree(d)
