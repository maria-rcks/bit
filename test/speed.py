"""speed.py BIT REPO RUNS: read-only commands in a real clone, git and ours one after the other. Prints medians and slowest."""
import os, statistics as st, subprocess, sys, time
B, R, N = os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]); E = {**os.environ, "GIT_OPTIONAL_LOCKS": "0", "LANG": "C.UTF-8"}; X = {**E, "BLOOD_GIT_ORIGINAL": os.path.join(os.path.dirname(os.path.abspath(__file__)), "exit97")}
def run(a, e=E): t = time.perf_counter(); p = subprocess.run(a, cwd=R, env=e, capture_output=True); return (time.perf_counter() - t) * 1000, (p.returncode, p.stdout, p.stderr)
print(f"start any program {st.median(run(['/usr/bin/true'])[0] for _ in range(20)):.2f} ms")
for c in """show HEAD:package.json|show HEAD:pnpm-lock.yaml|show HEAD~20|show --stat HEAD~20|log --oneline -5|log --oneline -20 -- package.json|log -20 --stat|log --oneline HEAD~200..HEAD|log -5 --format=%h%x09%an%x09%s|diff|diff --stat|diff HEAD~1 HEAD|diff --stat HEAD~100 HEAD|diff HEAD~100 HEAD|diff --name-only HEAD~300..HEAD|diff HEAD~50...HEAD --stat|grep -n useEffectEvent|grep -n useEffectEvent -- apps/web/src|grep -n useEffectEvent HEAD|rev-parse HEAD|rev-parse --show-toplevel|rev-parse --short HEAD|merge-base HEAD HEAD~300|rev-list --count HEAD~500..HEAD|status --short|status|ls-files|ls-tree -r --name-only HEAD|branch --show-current|remote -v|for-each-ref|cat-file -p HEAD""".split("|"):
    a = c.split(" "); g, j = run(["git", *a])[1], run([B, *a], X)[1]
    if j[0] == 97: print(f"{'handed over':>12}  git {st.median(run(['git', *a])[0] for _ in range(3)):8.1f}   {c}"); continue
    o, n = [], []
    for _ in range(N): o.append(run(["git", *a])[0]); n.append(run([B, *a], X)[0])
    print(f"{'same' if g == j else 'DIFFERENT':>12}  git {st.median(o):8.1f} / {max(o):7.1f}   ours {st.median(n):7.1f} / {max(n):7.1f}   {st.median(o)/st.median(n):5.1f}x   {c}", flush=True)
