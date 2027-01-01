"""fuzz_status.py BIT SECONDS JOBS [SEED]: git status over random working trees and ignore rules, git against ours.
`exit97` stands in for the original, so only our own answers are compared."""
import fuzz_log, collections, multiprocessing as mp, os, random, shutil, subprocess, sys, tempfile, time
BIT, SECS, JOBS = os.path.abspath(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3])
ENV = {"PATH": os.path.dirname(os.environ.get("GIT", "/opt/git-2.47.3/bin/git")) + ":/usr/bin:/bin", "LANG": "C.UTF-8", "GIT_OPTIONAL_LOCKS": "0"}
OURS = {**ENV, "BLOOD_GIT_SLOW": "1", "BLOOD_GIT_ORIGINAL": os.path.join(os.path.dirname(os.path.abspath(__file__)), "exit97")}
PARTS = ["a", "b", "src", "lib", "x.log", "x.o", "build", "node_modules", "a b", "é", "foo.txt", "Foo.txt", ".env", "tmp1", "[x]", "a*b", "deep", "z.md", ".hidden", "q\"t"]
RULES = ["*.log", "*.o", "build", "build/", "/build", "node_modules/", "!keep", "!x.log", "src/*.o", "**/lib", "lib/**", "src/**/a", "/a", "a/", "[ab]", "[!a]", "foo.*", "*", "!*/", "!*.txt", "tmp?", "\\[x\\]", "a\\*b", "# note", "", "deep/*/b", "/src/lib/", ".env", "*.md ", "x.log\\ ", "!src/", "**", "a**b", "b**/*", "s**/a", "a**/b", "!l**/*", ".**/a", "/**/z.md", "src/", "[[:upper:]]*", "é", "F*", "\r", "/*", "!/src", "b/a", "**/src/**", "foo.txt\r"]
def path(r): return "/".join(r.choice(PARTS) for _ in range(r.choice([1, 1, 2, 2, 3, 4])))
def write(d, p, r):
    f = f"{d}/{p}"
    try: os.makedirs(os.path.dirname(f), exist_ok=True); open(f, "w").write(r.choice(["", "x\n", "y\n" * r.randrange(1, 30)]))
    except OSError: return False
    return True
def rules(d, r):
    for _ in range(r.choice([0, 1, 1, 2, 3])):
        base = r.choice(["", "", os.path.dirname(path(r)) + "/"])
        try: os.makedirs(f"{d}/{base}", exist_ok=True); open(f"{d}/{base}.gitignore", "w").write("\n".join(r.choice(RULES) for _ in range(r.randrange(1, 6))) + r.choice(["", "\n"]))
        except OSError: pass
def make(r, d):
    def g(*a): return subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x", *a], cwd=d, env={**ENV, "HOME": d + "/.home"}, capture_output=True)
    g("init", "-q", "-b", "main"); os.makedirs(d + "/.home/.config/git"); open(d + "/.git/info/exclude", "a").write("/.home\n" + r.choice(["", "*.o\n", "tmp1\n"]))
    if r.random() < .3: open(d + "/.home/.config/git/ignore", "w").write(r.choice(RULES) + "\n")
    if r.random() < .2: open(d + "/.home/own", "w").write(r.choice(RULES) + "\n"); g("config", "--global", "core.excludesFile", r.choice(["~/own", d + "/.home/own", "~/none"]))
    if r.random() < .5: rules(d, r)
    for _ in range(r.randrange(1, 25)): write(d, path(r), r)
    if r.random() < .3: os.symlink(r.choice(["src", "nope", "a"]), d + "/early")
    g("add", "-A", *([] if r.random() < .7 else ["-f"])); g("commit", "-qm", "1", "--allow-empty")
    if r.random() < .5:  # an upstream ahead, behind or both
        g("branch", "up"); [g("commit", "-qm", "o", "--allow-empty") for _ in range(r.randrange(3))]
        t = g("rev-parse", "HEAD~1" if r.random() < .3 else "up").stdout.decode().strip() or "HEAD"
        for _ in range(r.randrange(3)): t = g("commit-tree", "up^{tree}", "-p", t, "-m", f"u{r.random()}").stdout.decode().strip()
        g("update-ref", "refs/remotes/origin/main", t); g("branch", "-D", "up"); g("config", "remote.origin.url", "x"); g("config", "remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*"); g("config", "branch.main.remote", "origin"); g("config", "branch.main.merge", r.choice(["refs/heads/main", "refs/heads/main", "refs/heads/gone"]))
    if r.random() < .3:  # submodules: not checked out, gone, or a real repository
        for s in r.sample(["sub", "src/sub", "deep/m"], r.randrange(1, 4)):
            if os.path.lexists(f"{d}/{s}"): continue
            g("update-index", "--add", "--cacheinfo", f"160000,{'1' * 40},{s}"); k = r.random()
            if k < .8: os.makedirs(f"{d}/{s}", exist_ok=True)
            if k < .1: subprocess.run(["git", "init", "-q", f"{d}/{s}"], env={**ENV, "HOME": d + "/.home"})
            if .1 < k < .3: open(f"{d}/{s}/stray", "w").write("x")
        if r.random() < .8: g("commit", "-qm", "subs")
    if r.random() < .15: g("checkout", "-q", "--detach")
    if r.random() < .5: rules(d, r)
    for _ in range(r.randrange(12)): write(d, path(r), r)
    tracked = [t for t in g("ls-files", "-z").stdout.decode().split("\0") if t]
    for t in r.sample(tracked, min(len(tracked), r.randrange(5))):
        k = r.random()
        try:
            if k < .3: os.unlink(f"{d}/{t}")
            elif k < .45: os.chmod(f"{d}/{t}", 0o755)
            elif k < .6: os.renames(f"{d}/{t}", f"{d}/{path(r)}")
            elif k < .7: os.utime(f"{d}/{t}", (5, 5))
            else: write(d, t, r)
        except OSError: pass
        if r.random() < .3: g("add", "-A", "--", t)
    if r.random() < .3: g("add", "-A")
    for _ in range(r.randrange(4)): os.makedirs(f"{d}/{path(r)}", exist_ok=True) if r.random() < .5 and not os.path.exists(f"{d}/{path(r)}") else write(d, path(r), r)
    if r.random() < .2:
        try: os.symlink(r.choice(["src", "nope", "a"]), f"{d}/link{r.randrange(3)}")
        except OSError: pass
    fuzz_log.tuned(r, g); fuzz_log.links(r, g, d)
def worker(seed):
    r = random.Random(seed); end = time.time() + SECS; c = collections.Counter(); bad = []
    while time.time() < end:
        d = tempfile.mkdtemp(prefix="sfuzz."); e = {**ENV, "HOME": d + "/.home"}; n = {**OURS, "HOME": d + "/.home"}
        try:
            try: make(r, d)
            except OSError: continue
            fuzz_log.sparse(r, d, e)
            names = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=d, env=e, capture_output=True).stdout.decode().split("\0")[:-1]
            chosen = r.sample(names, min(2, len(names))) or ["."]
            for a in (["--short"], [], ["-sb"], ["--porcelain"], ["-uno"], ["-s", "-uall"], ["-sb", "-uno"],
                      ["--porcelain", "-z", "-b"], ["--porcelain", "--", *chosen], ["-sz", "-uall", "--", "."],
                      ["--porcelain=v1", "-z", "--", os.path.dirname(chosen[0]) or "."], ["-s", "-uno", "--", chosen[0]], r.choice([["--column"], ["--column=dense", "-uall"], ["--column=row", "--ignored"], ["--column=row,dense"], ["-uall", "--column=plain"], ["--column=auto"]]),
                      *[["check-ignore", *r.choice([[], ["-v"], ["-v", "-n"], ["--no-index"], ["--no-index", "-v"]]), *[r.choice([path(r), path(r) + "/", *chosen, "../" + path(r), "."]) for _ in range(r.choice([1, 2, 4]))]] for _ in range(4)]):
                a = a if a and a[0] == "check-ignore" else ["status", *a]; w, f, x = fuzz_log.around(r, d); x = {**x, "COLUMNS": str(r.choice([20, 45, 80, 200]))}; j = subprocess.run([BIT, *f, *a], cwd=w, env={**n, **x}, capture_output=True); c["commands"] += 1
                if j.returncode == 97 and not j.stdout and not j.stderr: c["handed over"] += 1; os.environ.get("HANDS") and print("HAND", *f, *a); continue
                g = subprocess.run(["git", *f, *a], cwd=w, env={**e, **x}, capture_output=True); c["answered"] += 1; fuzz_log.note(c, d, w, f, x); c["lines"] += g.stdout.count(b"\n")
                if (g.returncode, g.stdout, g.stderr) != (j.returncode, j.stdout, j.stderr):
                    c["WRONG"] += 1
                    if len(bad) < 3:
                        ig = {os.path.relpath(os.path.join(q, ".gitignore"), d): open(os.path.join(q, ".gitignore")).read() for q, _, f in os.walk(d) if ".gitignore" in f}
                        bad.append((seed, f, a, w[len(d):], x, g.returncode, j.returncode, j.stderr[:200], "git only", sorted(set(g.stdout.split(b"\n")) - set(j.stdout.split(b"\n")))[:5], "ours only", sorted(set(j.stdout.split(b"\n")) - set(g.stdout.split(b"\n")))[:5], str(ig)[:300]))
        finally: shutil.rmtree(d, ignore_errors=True)
    return c, bad
if __name__ == "__main__":
    base = int(sys.argv[4]) if len(sys.argv) > 4 else int(time.time())
    with mp.Pool(JOBS) as p: rs = p.map(worker, [base * 100 + i for i in range(JOBS)])
    t = collections.Counter()
    for c, _ in rs: t.update(c)
    print("seed", base, dict(sorted(t.items())), "WRONG", t["WRONG"])
    for _, b in rs:
        for x in b[:2]: print("  ", *x, sep=" | ")
