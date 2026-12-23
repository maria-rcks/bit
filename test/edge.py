"""edge.py BIT: histories that end early or were changed afterwards, git against ours. Not random, some seconds.

In a shallow clone the last commits have parents that aren't there, and git leaves them out of everything but `cat-file`. Replace refs and
grafts give a commit other parents. Every form that shows or follows parents runs at each of the newest commits, with and without a
commit graph. Output, exit code and errors have to be the same, or the call handed over."""
import collections, multiprocessing as mp, os, shutil, subprocess, sys, tempfile
BIT = os.path.abspath(sys.argv[1]); STUB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "exit97")
GIT = os.environ.get("GIT", "/opt/git-2.47.3/bin/git")
ENV = {"PATH": "/usr/bin:/bin", "HOME": "/nonexistent", "LANG": "C.UTF-8", "GIT_CONFIG_NOSYSTEM": "1", "GIT_OPTIONAL_LOCKS": "0", **{f"GIT_{w}_{k}": "a" for w in ("AUTHOR", "COMMITTER") for k in ("NAME", "EMAIL")}}
OURS = {**ENV, "BLOOD_GIT_SLOW": "1", "BLOOD_GIT_ORIGINAL": STUB}
def git(d, *a, t=0): return subprocess.run([GIT, *a], cwd=d, env={**ENV, "GIT_AUTHOR_DATE": f"{1700000000 + t} +0000", "GIT_COMMITTER_DATE": f"{1700000000 + t} +0000"}, capture_output=True)
def origin(d):
    """Twelve commits on main with a merge near each end, so that some depth cuts through a merge."""
    os.mkdir(d); git(d, "init", "-q", "-b", "main"); n = 0
    def commit(name):
        nonlocal n; n += 1; open(f"{d}/{name}", "a").write(f"line {n}\n"); git(d, "add", "-A"); git(d, "commit", "-qm", f"c{n}", t=n * 1000)
    def merge(k):
        nonlocal n; git(d, "checkout", "-qb", f"side{k}", "HEAD~1"); commit(f"s{k}"); commit(f"s{k}"); git(d, "checkout", "-q", "main"); n += 1; git(d, "merge", "-q", "--no-ff", "-m", f"m{k}", f"side{k}", t=n * 1000)
    for _ in range(3): commit("f")
    merge(1); commit("f"); commit("g"); merge(2); commit("f"); commit("f")
KINDS = ["whole"] + [f"depth {k}" for k in range(1, 8)] + ["replace", "graft", "replace in depth 4"]
FORMATS = ["%p", "%P", "%h %p %s", "%H%n%P", "%t %P"]
def commands(ids):
    forms = [f"--format={x}" for x in FORMATS] + ["--oneline", "--stat", "-p", "--raw", "--name-only", "--pretty=full", "--pretty=raw"]
    limits = [[], ["-5"], ["-1"], ["--merges", "-5"], ["--no-merges", "-5"], ["--first-parent", "-5"], ["--reverse", "-5"], ["--all", "-9"], ["--max-parents=0"], ["--min-parents=1", "-9"], ["-5", "--parents"], ["-5", "--children"], ["-5", "--graph"], ["-5", "--boundary"], ["-9", "--diff-filter=A"], ["-9", "-Sline 1"]]
    out = [["log", *o, f] for o in limits for f in forms] + [["log", *o, f, "--", *p] for o in ([], ["-9"], ["-9", "--merges"], ["-9", "--diff-filter=A"], ["-9", "-Sline 1"]) for f in forms for p in (["f"], ["g", "s1"])]
    out += [["rev-list", *o, "HEAD"] for o in ([], ["--parents"], ["--children"], ["--count"], ["--merges"], ["--no-merges"], ["--max-parents=0"], ["--parents", "-4"], ["--parents", "--first-parent"], ["--count", "--merges"], ["--reverse", "--parents"], ["--all", "--parents"], ["--objects", "-3"], ["--boundary", "-3"])] + [["rev-list", "--parents", "HEAD", "--", "f"]]
    for c in ids:
        out += [["show", *o, c] for o in ([], ["-s"], ["--stat"], ["--raw"], ["--name-only"], ["--oneline"], *[["-s", f"--format={x}"] for x in FORMATS], ["--format=%P", "--raw"])]
        out += [["cat-file", "-p", c], ["rev-parse", c + "^"], ["rev-parse", c + "^2"], ["rev-parse", c + "~2"], ["rev-parse", c + "^@"], ["diff", c + "^", c], ["diff", "--stat", c + "^!"], ["log", "-3", "--format=%P", c], ["log", "--format=%h", c + "^!"], ["merge-base", c, "HEAD"], ["merge-base", "--is-ancestor", c, "HEAD"], ["diff-tree", "-r", c], ["blame", "-s", c, "--", "f"]]
    out += [["rev-parse", f"HEAD~{n}"] for n in range(1, 14)] + [["log", "-3", "--format=%h %p", f"HEAD~{n}"] for n in range(1, 9)] + [["diff", "--stat", f"HEAD~{n}", "HEAD"] for n in range(1, 9)] + [["log", "--oneline", f"HEAD~{n}..HEAD"] for n in range(1, 9)] + [["rev-list", "--count", "--left-right", f"HEAD~{n}...HEAD"] for n in range(1, 5)]
    return out + [["merge-base", "HEAD", b] for b in ("origin/side1", "origin/side2", "side1", "side2", "HEAD~3")] + [["status"], ["status", "-sb"], ["branch", "-vv"], ["branch", "-av"], ["for-each-ref"], ["describe", "--always"], ["log", "--format=%h%d %p", "-6", "--decorate"], ["blame", "-s", "f"], ["shortlog", "-s", "HEAD"], ["reflog"]]
def part(job):
    kind, graph = job; top = tempfile.mkdtemp(prefix="edge."); c = collections.Counter(); bad = []
    try:
        o = top + "/o"; d = top + "/r"; origin(o); depth = [w for w in kind.split() if w.isdigit()]
        subprocess.run([GIT, "clone", "-q", "--no-single-branch", *(["--depth", depth[0]] if depth else []), "file://" + o, d], env=ENV, capture_output=True)
        ids = git(d, "rev-list", "--all").stdout.decode().split()
        if "replace" in kind: git(d, "replace", "--graft", ids[1]); git(d, "replace", "--graft", ids[2], ids[3], ids[-1])
        if kind == "graft": open(d + "/.git/info/grafts", "w").write(f"{ids[1]} {ids[3]}\n{ids[4]}\n")
        if graph: git(d, "commit-graph", "write", "--reachable")
        for a in commands(ids):
            b = subprocess.run([BIT, *a], cwd=d, env=OURS, capture_output=True); c["commands"] += 1
            if b.returncode == 97: c["handed over"] += 1; continue
            g = subprocess.run([GIT, *a], cwd=d, env=ENV, capture_output=True); c["answered"] += 1
            if (g.returncode, g.stdout, g.stderr) != (b.returncode, b.stdout, b.stderr): bad.append((kind, "graph" if graph else "no graph", " ".join(a), g.returncode, b.returncode, g.stderr[:60], b.stderr[:60], g.stdout[-90:], b.stdout[-90:]))
    finally: shutil.rmtree(top, ignore_errors=True)
    return kind, c, bad
if __name__ == "__main__":
    with mp.Pool() as pool: got = pool.map(part, [(k, g) for k in KINDS for g in (False, True)], 1)
    total = 0
    for k in KINDS:
        t = collections.Counter(); [t.update(g[1]) for g in got if g[0] == k]; bad = [b for g in got if g[0] == k for b in g[2]]; total += len(bad); print(k, dict(t), "WRONG", len(bad))
        for b in bad[:int(os.environ.get("SHOW", 4))]: print("  ", *b, sep=" | ")
    sys.exit(1 if total else 0)
