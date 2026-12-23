"""cost.py BIT REPO: status and its parts, git against ours: wall, user and system milliseconds, and ours on 1 to 8 cores. Reads only.
On a busy machine compare user + system, not the wall time."""
import os, resource, subprocess, sys, time
B, R = os.path.abspath(sys.argv[1]), sys.argv[2]; E = {**os.environ, "GIT_OPTIONAL_LOCKS": "0"}
def run(g, c, cores=None):
    b = resource.getrusage(resource.RUSAGE_CHILDREN); s = time.perf_counter()
    subprocess.run([g, *c.split()], cwd=R, env=E, stdout=subprocess.DEVNULL, preexec_fn=(lambda: os.sched_setaffinity(0, sorted(os.sched_getaffinity(0))[:cores])) if cores else None)
    w = time.perf_counter() - s; a = resource.getrusage(resource.RUSAGE_CHILDREN); return [round(1000 * x) for x in (w, a.ru_utime - b.ru_utime, a.ru_stime - b.ru_stime)]
for c in ("status --short", "status --short -uno", "ls-files -o --exclude-standard"):
    for g in ("/usr/bin/git", B): print("git " if g != B else "ours", c, *(run(g, c) for _ in range(6)))
for n in (1, 2, 4, 8): print("ours on", n, "cores", *(run(B, "status --short", n) for _ in range(4)))
