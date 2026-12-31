"""fuzz_read.py BIT SECONDS JOBS: random git grep and git show commands in generated repositories, git against git.
`exit97` stands in for the original, so only our own answers are compared."""
import fuzz_log, multiprocessing as mp, os, random, subprocess, sys, tempfile, shutil, time, collections
JUDGE, SECS, JOBS = sys.argv[1], float(sys.argv[2]), int(sys.argv[3])
ENV = {"PATH": os.path.dirname(os.environ.get("GIT", "/opt/git-2.47.3/bin/git")) + ":/usr/bin:/bin", "LANG": "C.UTF-8", "GIT_OPTIONAL_LOCKS": "0"}
NEW = {**ENV, "BLOOD_GIT_SLOW": "1", "BLOOD_GIT_ORIGINAL": os.path.join(os.path.dirname(os.path.abspath(__file__)), "exit97")}
W = ["foo", "bar", "foobar", "Foo", "FOO", "a", "b", "x1", "_id", "$store", "a.b", "a*b", "(x)", "[k]", "é", "naïve", "—", "日本", "ſet", "K", "foo-bar", "{", "}", "\\n", "\\", "^", "|", "+", "?", "/", "\"q\"", "'", "import", "0", "42", "\u00a0", "\u2003", "٣", "\u0301", "ß", "\r", "\t", "\f"]
def line(r): return r.choice(["", "", " ", "  "]).join(r.choice(W) + r.choice(["", " "]) for _ in range(r.randrange(0, 7)))
def content(r):
    k = r.random()
    b = "\n".join(line(r) for _ in range(r.randrange(0, 40))).encode()
    if k < .6: b += b"\n"
    if k > .9: 
        for _ in range(r.randrange(1, 6)): i = r.randrange(len(b) + 1); b = b[:i] + r.choice([b"\0", b"\xff", b"\xc3", b"\x80\n", b"\xe2\x84"]) + b[i:]
    if .8 < k < .87:
        for _ in range(r.randrange(1, 5)): i = r.randrange(len(b) + 1); b = b[:i] + b"\0" + b[i:]
        if r.random() < .5: b = b"pad foo\n" * 1100 + b
    if k > .97: b = b"pad foo\n" * 1100 + b"\0" + b
    return b
NAMES = ["a.ts", "b.ts", "c.md", "README.md", "src/a.ts", "src/b.tsx", "src/lib/deep.ts", "src/lib/x y.ts", "src2/a.ts", "docs/é.md", "docs/q\"q.md", "docs/plain.md", "lib", "-dash", "pkg/a/b/c/d.ts", "pkg/a.ts", "pkg/a-b.ts", "gone.ts", "link", "run.sh", "main", "s*r.ts"]
PATS = ["foo", "bar", "foo\\|bar", "foo|bar", "^foo", "bar$", "^$", "fo*", "fo\\+", "fo+", "a.b", "a\\.b", "\\bfoo\\b", "\\w\\+", "\\w+", "[a-c]", "[^a-z]", "[[:space:]]foo", "[[:alpha:]]", "[[:digit:]]\\+", "x\\{1,2\\}", "o{2}", "\\(foo\\)", "(foo|bar)x", "$store", "\\$store", "é", ".", "\\s", "\\S\\+", "\\W", "[]a]", "[\\n]", "\\.", "*", "\\", "a\\", "(", ")", "[", "{", "a{", "^*", "foo$bar", "a^b", "\\<foo", "x*", "日", "—", "import.*foo", "f[o]o", "\\d", "K", "s", "FOO", "foo.*bar\\|^a", "[0-9]", "\\(a\\|b\\)*", "", " ", "\"q\"", "nomatch", "(x)", "[k]", "{", "}", "\\t", "+", "?", "a?b", "|", "a||b", "\\n"]
def pattern(r):
    if r.random() < .75: return r.choice(PATS)
    return "".join(r.choice(PATS + W) for _ in range(r.randrange(1, 4)))
def make(r, d):
    def g(*a): subprocess.run(["git", *a], cwd=d, env={**ENV, "HOME": d, "GIT_AUTHOR_NAME": "x", "GIT_AUTHOR_EMAIL": "x", "GIT_COMMITTER_NAME": "x", "GIT_COMMITTER_EMAIL": "x", "GIT_AUTHOR_DATE": "1700000000 +0000", "GIT_COMMITTER_DATE": "1700000000 +0000"}, check=True, capture_output=True)
    g("init", "-q", "-b", "main"); 
    for step in range(3):
        for n in NAMES:
            if r.random() < .8 and n != "link":
                p = os.path.join(d, n); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(content(r))
        if not os.path.lexists(d + "/link"): os.symlink("a.ts", d + "/link")
        if r.random() < .3: open(d + "/.gitattributes", "w").write(r.choice(["* text=auto eol=lf\n", "*.md -diff\n", "*.ts linguist-generated\n", "*.bin binary\n"]))
        g("add", "-A"); g("commit", "-qm", str(step), "--allow-empty")
        if step == 0: g("tag", "-a", "v1", "-m", "t"); g("branch", "side"); g("tag", "src")
        if step == 1 and r.random() < .6: g("repack", "-adq", "--write-midx"); g("pack-refs", "--all")
    if r.random() < .5: g("repack", "-dq")
    for n in ("gone.ts",):
        if os.path.exists(f"{d}/{n}"): os.unlink(f"{d}/{n}")
    if r.random() < .5: open(d + "/a.ts", "wb").write(content(r))
    if r.random() < .3: os.unlink(d + "/run.sh") if os.path.exists(d + "/run.sh") else None; os.makedirs(d + "/run.sh", exist_ok=True)
    open(d + "/untracked.ts", "w").write("foo\n")
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=d, env={**ENV, "HOME": d}, capture_output=True, text=True).stdout.strip()
def command(r, sha):
    rev = lambda: r.choice(["HEAD", "main", "side", "v1", "src", sha, sha[:7], sha[:4], "refs/heads/main", "heads/side", "nope", "tags/v1", "HEAD~1", "HEAD~1", "main^", "a.ts", sha.upper()[:9]])
    path = lambda: r.choice(NAMES + ["src", "src/", "src/lib", "pkg/a", "*.ts", "src/*.ts", "*a*", "src/?.ts", "docs", ".", "./src", "nope", "**/a.ts", "a.ts/", "src/*", "lib/", "*", ":!*.md", ":!src", ":^*/a.ts", ":!src/lib/", ":!a.ts"])
    if r.random() < .15: return ["show", rev() + ":" + path()]
    a = ["grep"]
    for f, p in (("-n", .7), ("-i", .2), ("-l", .15), ("-c", .08), ("-w", .12), ("-F", .12), ("-E", .3)):
        if r.random() < p: a.append(f)
    if r.random() < .25: a += r.choice([["-A", "1"], ["-B2"], ["-C", "1"], ["-3"], ["-A2", "-B", "1"], ["-C0"]])
    a.append(pattern(r))
    if r.random() < .35: a += [rev() for _ in range(r.choice([1, 1, 1, 2]))]
    if r.random() < .55: a += (["--"] if r.random() < .8 else []) + [path() for _ in range(r.choice([1, 1, 2, 3]))]
    return a
def worker(seed):
    r = random.Random(seed); end = time.time() + SECS; c = collections.Counter(); bad = []
    while time.time() < end:
        d = tempfile.mkdtemp(prefix="gfuzz."); e = {**ENV, "HOME": d}; n = {**NEW, "HOME": d}
        try:
            sha = make(r, d); fuzz_log.sparse(r, d, {**ENV, "HOME": d})
            for _ in range(250):
                a = command(r, sha); w, f, x = fuzz_log.around(r, d)
                j = subprocess.run([JUDGE, *f, *a], cwd=w, env={**n, **x}, capture_output=True)
                c["commands"] += 1; k = a[0]
                if j.returncode == 97 and not j.stdout and not j.stderr: c[k + " handed over"] += 1; continue
                g = subprocess.run(["git", *f, *a], cwd=w, env={**e, **x}, capture_output=True); c[k + " answered"] += 1; fuzz_log.note(c, d, w, f, x); c[k + " with output"] += bool(g.stdout)
                if (g.returncode, g.stdout, g.stderr) != (j.returncode, j.stdout, j.stderr):
                    c["WRONG"] += 1
                    if len(bad) < 6: bad.append((seed, a, g.returncode, j.returncode, g.stderr[:80], j.stderr[:80], next(((x, y) for x, y in zip(g.stdout.split(b"\n") + [None] * 9999, j.stdout.split(b"\n") + [None]) if x != y), None)))
        finally: shutil.rmtree(d)
    return c, bad
if __name__ == "__main__":
    base = int(sys.argv[4]) if len(sys.argv) > 4 else int(time.time())
    with mp.Pool(JOBS) as p: rs = p.map(worker, [base * 100 + i for i in range(JOBS)])
    t = collections.Counter()
    for c, _ in rs: t.update(c)
    print("seed", base, dict(sorted(t.items())), "WRONG", t["WRONG"])
    for _, b in rs:
        for x in b: print("  ", x)
