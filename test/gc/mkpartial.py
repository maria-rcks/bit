# ~/bit-case/partial: a blob:none clone with 3 promisor remotes that can't be reached, 72,000 refs, 7,400 packs, 143,000 loose objects, 216 worktrees.
import os, random, subprocess, time
from concurrent.futures import ThreadPoolExecutor
G = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); H = os.path.expanduser('~/bit-case'); SRC = H + '/src.git'; R = H + '/partial'; r = random.Random(11); t0 = time.time(); now = int(t0); DAY = 86400
os.environ.update(HOME='/tmp/nohome', GIT_NO_LAZY_FETCH='1', GIT_AUTHOR_NAME='a', GIT_AUTHOR_EMAIL='a@example.com', GIT_COMMITTER_NAME='a', GIT_COMMITTER_EMAIL='a@example.com')
def say(*a): print('%6.1f' % (time.time() - t0), *a, flush=True)
def git(*a, inp=None, cwd=SRC, env=None): return subprocess.run([G, *a], input=inp, cwd=cwd, check=True, capture_output=True, env=env).stdout
assert not os.path.exists(R); git('init', '-q', '-b', 'master', R, cwd=H); C = R + '/.git'; PD = C + '/objects/pack'; ST = C + '/stage'; os.mkdir(ST); ALT = dict(os.environ, GIT_ALTERNATE_OBJECT_DIRECTORIES=SRC + '/objects')
first = git('rev-list', '--first-parent', 'master').decode().split(); X = first[4200]
old = [l.split()[0] for l in git('rev-list', '--objects', '--filter=blob:none', X).splitlines()]
new = [l.split()[0] for l in git('rev-list', '--objects', 'master', '--not', X).splitlines()]
say('remote', len(old), 'local', len(new))
picks = [first[int(4200 + i * 300)] for i in range(40)]; blobs = set()
for c in picks: blobs.update(l.split()[2] for l in git('ls-tree', '-r', c).splitlines() if l.split()[1] == b'blob')
blobs = sorted(blobs - set(new)); r.shuffle(blobs); say('blobs fetched later', len(blobs))
def pack(chunk, promisor):
    n = git('pack-objects', '-q', '--delta-base-offset', '--threads=2', ST + '/pack', inp=b'\n'.join(dict.fromkeys(chunk)) + b'\n').split()[0].decode()
    if promisor: open(ST + '/pack-%s.promisor' % n, 'w').write('')
cut = len(old) // 2; jobs = [(old[cut + i * (cut // 12): cut + (i + 1) * (cut // 12) + 20], True) for i in range(12)]                 # the clone itself
fetch = old[:cut + 20]; k = 4300; jobs += [(fetch[i::k] if i % 3 == 0 else fetch[i * len(fetch) // k:(i + 1) * len(fetch) // k + 4], True) for i in range(k)]
fetch_all = set(o for c, _ in jobs for o in c); jobs.append(([o for o in old if o not in fetch_all] or old[:3], True))
k = 3000; jobs += [(blobs[i::k] + r.sample(old, 1), True) for i in range(k)]
local_packs = 7400 - len(jobs); loose = new[:]; r.shuffle(loose); packed, loose = loose[:local_packs * 40], loose[local_packs * 40:]
jobs += [(packed[i::local_packs], False) for i in range(local_packs)]
with ThreadPoolExecutor(12) as ex: list(ex.map(lambda j: pack(*j), jobs))
say('packs', len(jobs))
git('unpack-objects', '-q', cwd=R, inp=git('pack-objects', '-q', '--stdout', inp=b'\n'.join(loose) + b'\n')); extra = max(0, 143000 - len(loose))
def junk(i): git('fast-import', '--quiet', cwd=R, inp=b''.join(b'blob\ndata <<E\njunk %d %d\nE\n' % (i, j) for j in range(extra // 12)), env=dict(os.environ))
os.makedirs(R + '/junk'); git('config', 'fastimport.unpackLimit', '10000000', cwd=R)
with ThreadPoolExecutor(12) as ex: list(ex.map(junk, range(12)))
git('config', '--unset', 'fastimport.unpackLimit', cwd=R); os.rmdir(R + '/junk'); say('loose', len(loose) + extra)

cs = [c for c in git('rev-list', X).decode().split()]
with open(C + '/config', 'a') as f:
    for n in ('origin', 'upstream', 'fork'): f.write('[remote "%s"]\n\turl = file:///nowhere/%s\n\tfetch = +refs/heads/*:refs/remotes/%s/*\n\tpromisor = true\n\tpartialclonefilter = blob:none\n' % (n, n, n))
    f.write('[extensions]\n\tpartialClone = origin\n')
subprocess.run(['sed', '-i', 's/repositoryformatversion = 0/repositoryformatversion = 1/', C + '/config'], check=True)
def refs():
  global lines
  lines = ['refs/remotes/%s/pr/%d' % (r.choice(['origin', 'upstream', 'fork']), i) for i in range(72000)]
  open(C + '/packed-refs', 'w').write('# pack-refs with: peeled fully-peeled sorted \n' + ''.join('%s %s\n' % (r.choice(cs), n) for n in sorted(lines[:60000])) )
  for n in lines[60000:]:
      a, b = r.choice(cs), None; i = r.randrange(len(cs)); a = cs[i]; b = cs[min(len(cs) - 1, i + r.randrange(1, 400))]
      for p in (C + '/' + n, C + '/logs/' + n): os.makedirs(os.path.dirname(p), exist_ok=True)
      open(C + '/' + n, 'w').write(a + '\n'); z = r.choice(cs)
      open(C + '/logs/' + n, 'w').write('%s %s a <a@example.com> %d +0000\tfetch\n%s %s a <a@example.com> %d +0000\tfetch: forced\n%s %s a <a@example.com> %d +0000\tfetch\n' % ('0' * 40, b, now - r.choice([50, 100, 150]) * DAY, b, r.choice([a, z, b]), now - r.choice([40, 60]) * DAY, b, a, now - 3 * DAY))
m = first[0]; git('update-ref', 'refs/heads/master', m, cwd=R, env=ALT); git('read-tree', 'master', cwd=R, env=ALT)
ws = [first[int(i * 6000 / 216)] for i in range(216)]
for i, c in enumerate(ws): git('worktree', 'add', '-q', '--no-checkout', '-b', 'work/%d' % i, H + '/ptrees/%d' % i, c, cwd=R, env=ALT)
def fill(i):
    w = H + '/ptrees/%d' % i; git('read-tree', 'HEAD', cwd=w, env=ALT); o = git('hash-object', '-w', '--stdin', cwd=w, env=ALT, inp=b'work %d\n' % i).decode().strip()
    git('update-index', '--add', '--cacheinfo', '100644,%s,extra' % o, cwd=w, env=ALT); t = git('write-tree', '--missing-ok', cwd=w, env=ALT).decode().strip()
    c = git('commit-tree', t, '-p', 'HEAD', '-m', 'dropped', cwd=w, env=ALT).decode().strip(); git('update-ref', 'HEAD', c, cwd=w, env=ALT); git('update-ref', 'HEAD', 'HEAD~1', cwd=w, env=ALT)
with ThreadPoolExecutor(12) as ex: list(ex.map(fill, range(216)))
n = 0
for a in os.listdir(C + '/objects'):
    if len(a) == 2:
        for f in os.listdir(C + '/objects/' + a):
            if n % 3 == 0: os.utime('%s/objects/%s/%s' % (C, a, f), (now - 30 * DAY,) * 2)      # old enough to drop, when nothing needs it
            n += 1
say('worktrees'); refs(); say('refs')
for f in os.listdir(ST): os.rename(ST + '/' + f, PD + '/' + f)
print(git('count-objects', '-v', cwd=R).decode().replace('\n', ' '), subprocess.run('du -sh %s; ls %s | grep -c promisor' % (R, PD), shell=True, capture_output=True, text=True).stdout)
say('missing', git('rev-list', '--objects', '--all', '--missing=print', cwd=R).count(b'\n?')); say('done')
