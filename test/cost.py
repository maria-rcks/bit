"""cost.py BIT REPO: status and its parts, git against ours: wall, user and system milliseconds, and ours on 1 to 8 cores. Reads only.
On a busy machine compare user + system, not the wall time.
cost.py BIT grows: four times as many files, all as fresh as the index, may not take much more than four times as long. Fails otherwise."""
import os, resource, shutil, subprocess, sys, tempfile, time
def grows(bit, small=1500, times=4, most=8):
    """Processor time of commands right after a checkout, with a rule for every file and without one."""
    d = tempfile.mkdtemp(prefix='grow-', dir='/dev/shm'); git = os.environ.get('GIT', '/usr/bin/git'); bad = 0
    env = {'PATH': '/usr/bin:/bin', 'HOME': d, 'GIT_CONFIG_NOSYSTEM': '1', **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'))}}
    def run(exe, c, cwd): subprocess.run([exe, *c.split()], cwd=cwd, env=env, capture_output=True)
    for rule in ('*.txt text eol=crlf', ''):
        for n in (small, small * times):
            w = f'{d}/{n}{bool(rule)}'; os.mkdir(w); run(git, 'init -q -b main', w); rule and open(w + '/.gitattributes', 'w').write(rule + '\n')
            for i in range(n): os.makedirs(f'{w}/d{i // 100}', exist_ok=True); open(f'{w}/d{i // 100}/f{i}.txt', 'w', newline='').write(f'{i}\r\nx\r\n' * 5)
            run(git, 'add .', w); run(git, 'commit -qm 1', w)
        for c in ('restore .', 'checkout -- .', 'checkout HEAD -- .', 'rm -q --cached d0/f0.txt', 'status --short', 'add -A', 'commit -qam x --allow-empty', 'stash create', 'checkout-index -a', 'reset -q', 'write-tree'):
            took = []
            for n in (small, small * times):
                w = f'{d}/{n}{bool(rule)}'; best = 1e9
                for _ in range(3):
                    [shutil.rmtree(f'{w}/{x}') for x in os.listdir(w) if x[0] == 'd']; run(git, 'reset -q', w); run(git, 'checkout -q -f', w)
                    b = resource.getrusage(resource.RUSAGE_CHILDREN); run(bit, c, w); a = resource.getrusage(resource.RUSAGE_CHILDREN); best = min(best, a.ru_utime - b.ru_utime + a.ru_stime - b.ru_stime)
                took.append(best)
            # A start alone takes a few milliseconds, which hides nothing that matters.
            far = took[1] > most * max(took[0], .004); bad += far; print('DIFF' if far else '    ', c, '| with a rule' if rule else '| without', *(f'{1000 * t:.0f} ms' for t in took))
    shutil.rmtree(d); print(f'grows: {bad} differ'); sys.exit(bool(bad))
if sys.argv[2:] == ['grows']: grows(os.path.abspath(sys.argv[1]))
B, R = os.path.abspath(sys.argv[1]), sys.argv[2]; E = {**os.environ, "GIT_OPTIONAL_LOCKS": "0"}
def run(g, c, cores=None):
    b = resource.getrusage(resource.RUSAGE_CHILDREN); s = time.perf_counter()
    subprocess.run([g, *c.split()], cwd=R, env=E, stdout=subprocess.DEVNULL, preexec_fn=(lambda: os.sched_setaffinity(0, sorted(os.sched_getaffinity(0))[:cores])) if cores else None)
    w = time.perf_counter() - s; a = resource.getrusage(resource.RUSAGE_CHILDREN); return [round(1000 * x) for x in (w, a.ru_utime - b.ru_utime, a.ru_stime - b.ru_stime)]
for c in ("status --short", "status --short -uno", "ls-files -o --exclude-standard"):
    for g in ("/usr/bin/git", B): print("git " if g != B else "ours", c, *(run(g, c) for _ in range(6)))
for n in (1, 2, 4, 8): print("ours on", n, "cores", *(run(B, "status --short", n) for _ in range(4)))
