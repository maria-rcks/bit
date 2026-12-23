# Builds ~/bit-case/repo: 7,400 packs, 143,000 loose objects, 216 worktrees. Source: public git/git, read only.
import os, random, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
PACKS, LOOSE, TREES, JOBS = 7400, 143000, 216, 14
G = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); H = os.path.expanduser('~/bit-case'); SRC = H + '/src.git'; R = H + '/repo'
os.environ.update(GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_SYSTEM='/dev/null', GIT_AUTHOR_NAME='a', GIT_AUTHOR_EMAIL='a@example.com', GIT_COMMITTER_NAME='a', GIT_COMMITTER_EMAIL='a@example.com')
t0 = time.time()
def say(*a): print('%6.1f' % (time.time() - t0), *a, flush=True)
def git(*a, inp=None, cwd=SRC): return subprocess.run([G, *a], input=inp, cwd=cwd, check=True, capture_output=True).stdout
os.makedirs(H, exist_ok=True)
if not os.path.exists(SRC): git('clone', '-q', '--bare', 'https://github.com/git/git', SRC, cwd=H)
say('cloned')
assert not os.path.exists(R), 'case already built'
objs = [l.split()[0] for l in git('rev-list', '--objects', '--all').splitlines()]
say('objects', len(objs))
git('init', '-q', '-b', 'master', R, cwd=H); git('config', 'gc.auto', '0', cwd=R)
r = random.Random(7); PD = R + '/.git/objects/pack'
loose, packed = objs[:LOOSE], objs[LOOSE:]
git('unpack-objects', '-q', cwd=R, inp=git('pack-objects', '-q', '--stdout', inp=b'\n'.join(loose) + b'\n'))
say('loose done')
step = len(packed) / PACKS
def one(i):
    a, b = int(i * step), int((i + 1) * step)
    chunk = packed[a:b] + r.sample(packed, 6)          # fetches repeat the bases of thin packs
    git('pack-objects', '-q', '--delta-base-offset', '--threads=1', PD + '/pack', inp=b'\n'.join(dict.fromkeys(chunk)) + b'\n')
with ThreadPoolExecutor(JOBS) as ex: list(ex.map(one, range(PACKS)))
say('packs done')
shutil.copy(SRC + '/packed-refs', R + '/.git/packed-refs')
git('reset', '-q', '--hard', 'master', cwd=R)
commits = git('rev-list', '--first-parent', 'master').decode().split()
picks = [commits[int(i * len(commits) / TREES)] for i in range(TREES)]
for i, c in enumerate(picks): git('worktree', 'add', '-q', '--no-checkout', '-b', 'work/%d' % i, H + '/trees/%d' % i, c, cwd=R)
say('worktrees added')
def fill(i):
    w = H + '/trees/%d' % i
    git('reset', '-q', '--hard', cwd=w)
    open(w + '/extra-%d.txt' % i, 'w').write('work %d\n' % i * 50)
    git('add', '-A', cwd=w)                             # staged only: must survive gc
    git('commit', '-q', '--allow-empty', '-m', 'dropped %d' % i, cwd=w)
    git('reset', '-q', '--soft', 'HEAD~1', cwd=w)       # reachable from the reflog only
with ThreadPoolExecutor(JOBS) as ex: list(ex.map(fill, range(TREES)))
say('worktrees filled')
print(git('count-objects', '-v', cwd=R).decode()); print(subprocess.run(['du', '-sh', R, H + '/trees'], capture_output=True, text=True).stdout)
say('done')
