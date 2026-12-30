"""fuzz_short.py BIT SECONDS JOBS [SEED]: how long short object names are, git against ours, in repositories with a multi-pack index
whose object count is close to where names get one digit longer. git 2.47 counts a pack of that index again once it has read from it."""
import collections, multiprocessing as mp, os, random, shutil, subprocess, sys, tempfile, time
BIT, SECS, JOBS = os.path.abspath(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3])
ENV = {"PATH": os.path.dirname(os.environ.get("GIT", "/opt/git-2.47.3/bin/git")) + ":/usr/bin:/bin", "LANG": "C.UTF-8", "GIT_CONFIG_NOSYSTEM": "1", "GIT_OPTIONAL_LOCKS": "0", **{f"GIT_{w}_{k}": "x" for w in ("AUTHOR", "COMMITTER") for k in ("NAME", "EMAIL")}}
STUB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "exit97")
def make(r, d):
    """A history over two to five packs, and packs of blobs that only another branch has."""
    g = lambda *a, i=None: subprocess.run(["git", *a], cwd=d, env={**ENV, "HOME": d}, input=i, capture_output=True); g("init", "-q", "-b", "main"); n = 0; total = 0
    def pack(): g("repack", "-dq"); return int([l for l in g("count-objects", "-v").stdout.decode().split("\n") if "in-pack" in l][0].split()[1])
    def bulk(k, to): g("fast-import", "--quiet", "--force", i=b"commit refs/heads/%s\ncommitter x <x> 1600000000 +0000\ndata 1\nb\n" % to + b"".join(b"M 100644 inline b/%d/%d\ndata %d\n%s\n" % (i % 50, i, len(b"%s%d" % (to, i)), b"%s%d" % (to, i)) for i in range(k)) + b"\n")
    def history(k, wide):
        nonlocal n; out = b""
        for _ in range(k):
            n += 1; m = r.choice([b"fix: a", b"feat: b\n\nbody"]) + b" %d\n" % n
            out += b"commit refs/heads/main\nmark :%d\ncommitter x <x> %d +0000\ndata %d\n%s" % (n, 1700000000 + n * 100, len(m), m) + (b"from refs/heads/main^0\n" if out == b"" and n > 1 else b"from :%d\n" % (n - 1) if n > 1 else b"")
            for _ in range(r.randrange(1, 4)): out += b"M 100644 inline %s/f%d\ndata %d\n%d\n" % (r.choice([b"src", b"docs/a", b"lib"]), r.randrange(9), len(str(n * 7)), n * 7)
            for i in range(wide): out += b"M 100644 inline w%d/%d\ndata %d\n%s\n" % (n, i, len(b"w%d-%d" % (n, i)), b"w%d-%d" % (n, i))
            out += b"\n"
        g("fast-import", "--quiet", "--force", i=out)
    edge = r.choice([4096 * 4, 4096 * 4, 4096])  # names get longer when the count passes these
    for _ in range(r.randrange(2, 6)): history(r.randrange(1, 9), r.choice([0, 0, 20, 200, 900])); total = pack()
    if r.random() < .3: g("tag", "-a", "note", "-m", "t", "main~1"); total = pack()
    for name in r.sample([b"one", b"two", b"three"], r.choice([1, 1, 2, 3])):
        left = edge - total - r.choice([10, 60, 300, 1500, 5000]);
        if left > 50: bulk(r.choice([left, left, left // 2]), name); total = pack()
    g("reset", "-q", "--hard", "main"); g("multi-pack-index", "write")
    if r.random() < .3: history(1, r.choice([0, 100])); pack(); g("reset", "-q", "--hard", "main")  # one pack the index doesn't have
    if r.random() < .6: g("commit-graph", "write", "--reachable")
    if r.random() < .3: open(d + "/README", "w").write("x\n"); g("add", "README")
    return ["main", "HEAD", "HEAD", "HEAD~1", "HEAD~3", "main~2^{commit}", "one", *(["note"] if g("rev-parse", "note").returncode == 0 else [])]
def command(r, refs):
    v = lambda: r.choice(refs); k = r.randrange(10)
    if k < 4: return ["log", *r.choice([["--oneline"], ["--oneline"], ["--format=%h %s"], ["--format=%s %h"], ["--abbrev-commit"], ["--format=%h %p %t"], ["--format=%H"], ["--oneline", "--reverse"], ["--oneline", "--no-merges"], ["--oneline", "--skip=1"], ["--oneline", "--since=2020-01-01"], ["--oneline", "--all"], ["--oneline", "--decorate"]]), f"-{r.randrange(1, 9)}", *r.choice([[], [], [v()], [f"HEAD~{r.randrange(1, 5)}..HEAD"], ["--", "src"]])]
    if k < 6: return ["show", *r.choice([[], ["--oneline"], ["-s", "--oneline"], ["--format=%h"], ["--stat"], ["--raw"], ["--format=", "--raw"]]), v()]
    if k < 8: return ["diff", *r.choice([[], ["--raw"], ["--stat"], ["--name-only"]]), *r.choice([[v(), v()], [v(), v()], ["--cached"], ["--cached", v()], [v()], []])]
    return ["rev-parse", "--short", r.choice([v(), v(), "HEAD:src", v() + "^{tree}"])]
def worker(seed):
    r = random.Random(seed); end = time.time() + SECS; c = collections.Counter(); bad = []
    while time.time() < end:
        d = tempfile.mkdtemp(prefix="nfuzz."); e = {**ENV, "HOME": d}; n = {**e, "BLOOD_GIT_SLOW": "1", "BLOOD_GIT_ORIGINAL": STUB}
        try:
            refs = make(r, d); lengths = set()
            for _ in range(60):
                a = command(r, refs); j = subprocess.run([BIT, *a], cwd=d, env=n, capture_output=True); c["commands"] += 1
                g = subprocess.run(["git", *a], cwd=d, env=e, capture_output=True)
                if a[:2] == ["log", "--oneline"] and g.stdout: lengths |= {len(l.split(b" ")[0]) for l in g.stdout.split(b"\n") if l}
                if j.returncode == 97 and not j.stdout and not j.stderr: c["handed over"] += 1; continue
                c["answered"] += 1
                if (g.returncode, g.stdout, g.stderr) != (j.returncode, j.stdout, j.stderr):
                    c["WRONG"] += 1
                    if len(bad) < 3: x, y = g.stdout.split(b"\n"), j.stdout.split(b"\n"); i = next((i for i, (p, q) in enumerate(zip(x, y)) if p != q), 0); bad.append((seed, a, os.path.exists(d + "/.git/objects/info/commit-graph"), x[i][:70] if x else "", y[i][:70] if y else ""))
            c["repositories"] += 1; c["where one log has two lengths"] += len(lengths) > 1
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
