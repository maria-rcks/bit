"""fuzz_diff.py BIT SECONDS JOBS [SEED]: random `git diff` commands over repositories of edited files, git against ours.
`exit97` stands in for the original, so only our own answers are compared."""
import fuzz_log, collections, multiprocessing as mp, os, random, re, shutil, subprocess, sys, tempfile, time
BIT, SECS, JOBS = os.path.abspath(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3])
ENV = {"PATH": os.path.dirname(os.environ.get("GIT", "/opt/git-2.47.3/bin/git")) + ":/usr/bin:/bin", "LANG": "C.UTF-8", "GIT_OPTIONAL_LOCKS": "0"}
OURS = {**ENV, "BLOOD_GIT_SLOW": "1", "BLOOD_GIT_ORIGINAL": os.path.join(os.path.dirname(os.path.abspath(__file__)), "exit97")}
CODE = ["", "}", "{", "    }", "\t}", "  return x;", "function f%d() {", "if (a) {", "  if (b%d) {", "    call(%d);", "\tcall();", "// note", "end", "  x = %d", "int main%d(void)", "$x = 1", "_y", " ", "\t", "import a%d", "é%d", "  }, []);", "else {", "case %d:", "é" * 45, "a" * 79 + "é é", "日本" * 20 + " x", "x\udcff bad", "\f", "a b\r", "def f%d(self):", "pub fn g%d(a: u8) -> Self {", "## title %d", "class K%d: public X", "  foo->bar+=0x%dF;", "func (t *T) m%d() {", "\\\\section{s%d}", "#sel > .a%d {", "sub p%d {", "  public static void w%d(int a) {"]
# Everybody compresses in their own way; apply.py checks that these say the same.
def plain(d): return re.sub(rb'\n(?:literal|delta) \d+\n(?:[A-Za-z]\S+\n)+(?=\n)', b'\nDATA\n', d)
# How often git repeats a warning about line ends isn't ours to follow.
def said(e): return b"\n".join(dict.fromkeys(e.split(b"\n")))
def line(r, wide):
    s = r.choice(CODE); return s % r.randrange(wide) if "%d" in s else s
def fresh(r):
    n = r.choice([0, 1, 2, 5, 20, 60, 150, 400, 1500] if r.random() < .3 else [3, 10, 30, 80]); w = r.choice([2, 10, 1000]); return [line(r, w) for _ in range(n)]
def edit(r, l):
    l = list(l); w = r.choice([2, 10, 1000])
    for _ in range(r.choice([1, 1, 2, 3, 8, 40])):
        i = r.randrange(len(l) + 1); k = r.random(); n = r.choice([1, 1, 2, 4, 12])
        if k < .3: l[i:i] = [line(r, w) for _ in range(n)]
        elif k < .55: del l[i:i + n]
        elif k < .7: l[i:i + n] = [line(r, w) for _ in range(n)]
        elif k < .78: j = r.randrange(len(l) + 1); l[j:j] = l[i:i + n]
        elif k < .9: l[i:i + n] = [r.choice([lambda x: "  " + x, lambda x: x.strip(), lambda x: x + " ", lambda x: x.replace(" ", "  "), lambda x: "\t" + x, lambda x: x.replace(" ", "")])(x) for x in l[i:i + n]]
        else: b = l[i:i + n]; del l[i:i + n]; j = r.randrange(len(l) + 1); l[j:j] = b
    return l
def heavy(r, l):
    """Changes about half of a long file, which makes git give up on the shortest diff."""
    w = r.choice([3, 30, 3000]); out = []
    for x in l:
        k = r.random()
        if k < .25: continue
        out.append(line(r, w) if k < .45 else x)
        if k > .85: out += [line(r, w) for _ in range(r.randrange(1, 4))]
        if k > .995: out += l[r.randrange(len(l)):][:60]
    return out
def put(p, l, r):
    os.makedirs(os.path.dirname(p), exist_ok=True); b = "\n".join(l).encode("utf-8", "surrogateescape") + (b"\n" if r.random() < .85 and l else b"")
    if r.random() < .06: b += b"\0bin"
    open(p, "wb").write(b)
NAMES = [f"d{i%4}/{'sub/' if i%3==0 else ''}f{i}.c" for i in range(22)] + ["top.txt", "a b.txt", "é.txt", "q\"t.txt", "very/long/path/to/some/folder/with/many/parts/and/a/very_long_file_name_indeed.txt", "d0.c", "d0-x", "gone.txt"]
def make(r, d):
    def g(*a): subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x", *a], cwd=d, env={**ENV, "HOME": d}, check=True, capture_output=True)
    g("init", "-q", "-b", "main"); files = {}; big = r.random() < .3
    for step in range(3):
        for n in NAMES:
            if n in files and step == 2 and r.random() < .04: del files[n]; os.unlink(f"{d}/{n}"); continue
            if big and n in NAMES[:4]: files[n] = heavy(r, files[n]) if n in files else [line(r, r.choice([3, 30, 3000])) for _ in range(r.choice([1500, 4000, 9000]))]
            elif n in files and r.random() < .5: files[n] = edit(r, files[n])
            elif n not in files and r.random() < (.9 if step == 0 else .1): files[n] = fresh(r)
            else: continue
            put(f"{d}/{n}", files[n], r)
            if r.random() < .05: os.chmod(f"{d}/{n}", r.choice([0o755, 0o644]))
        for n in list(files):  # renames, some with edits, some within a folder, some to a taken last name
            if step and r.random() < .12:
                m = r.choice([f"moved/{os.path.basename(n)}", f"d{r.randrange(4)}/{os.path.basename(n)}", f"d{r.randrange(4)}/new{r.randrange(99)}.c", os.path.join(os.path.dirname(n), f"r{r.randrange(99)}.c"), "a/" + n])
                if m in files or os.path.exists(f"{d}/{m}"): continue
                files[m] = files.pop(n) if r.random() < .4 else edit(r, files.pop(n)); os.unlink(f"{d}/{n}"); put(f"{d}/{m}", files[m], r)
                if r.random() < .15: files[m + ".copy"] = files[m]; shutil.copy(f"{d}/{m}", f"{d}/{m}.copy")
        for n in ("ln", "ln2"):
            if r.random() < .15:
                if os.path.lexists(f"{d}/{n}"): os.unlink(f"{d}/{n}")
                if r.random() < .5: os.symlink(r.choice(["top.txt", "x", "d0"]), f"{d}/{n}")
                else: open(f"{d}/{n}", "w").write("plain\n")
        g("add", "-A"); g("commit", "-qm", str(step), "--allow-empty"); g("tag", f"t{step}")
        if step == 1 and r.random() < .5: g("repack", "-adq"); g("pack-refs", "--all")
    for n in list(files):
        k = r.random()
        if k < .15: put(f"{d}/{n}", edit(r, files[n]), r)
        elif k < .2: os.unlink(f"{d}/{n}")
        elif k < .25: os.utime(f"{d}/{n}", (1, 1))
        elif k < .32: os.chmod(f"{d}/{n}", r.choice([0o755, 0o644]))
        if r.random() < .1: g("add", "-A", "--", n) if os.path.exists(f"{d}/{n}") else None
    for n in r.sample(list(files), min(len(files), r.randrange(4))):  # staged, then changed back, or only its spaces changed
        p = f"{d}/{n}"
        if not os.path.exists(p): continue
        old = open(p, "rb").read(); open(p, "ab").write(b"staged\n"); g("add", "--", n)
        if r.random() < .7: open(p, "wb").write(old)
        if r.random() < .5: open(p, "wb").write(old.replace(b" ", b"  "))
    fuzz_log.tuned(r, g)
    if r.random() < .25: g("config", *r.choice([["core.whitespace", r.choice(["-blank-at-eol", "trailing-space", "-trailing-space", "indent-with-non-tab", "tab-in-indent", "cr-at-eol", "indent-with-non-tab,tabwidth=3", "-space-before-tab,cr-at-eol", "-blank-at-eof"])], ["diff.wsErrorHighlight", "all"], ["diff.colorMoved", "zebra"], ["diff.colorMovedWS", "ignore-all-space"]]))
    fuzz_log.spoken(r, d, {**ENV, "HOME": d}, NAMES, .3)
    if r.random() < .3: open(d + "/new.txt", "w").write("a\nb\n"); g("add", "new.txt")
def command(r):
    rev = lambda: r.choice(["HEAD", "main", "t0", "t1", "t2"])
    a = ["diff"] + r.choice([[], [], [], ["--cached"], ["--staged"], [rev()], ["HEAD"], [f"{rev()}..{rev()}"], [f"{rev()}..{rev()}"], [rev(), rev()], ["t0..t2"], ["t1.."], ["..t1"], ["--cached", rev()], ["t0...t1"]])
    a[1:1] = r.choice([[], [], [], ["--ignore-blank-lines"], ["--ignore-blank-lines", "--shortstat"], ["--stat"], ["--stat"], ["--numstat"], ["--shortstat"], ["--name-only"], ["--name-status"], ["-U0"], ["-U1"], ["-U10"], ["--unified=5"], ["-p"], ["--no-color"], ["-w"], ["-w"], ["-b"], ["--ignore-space-at-eol"], ["-w", "-b"], ["-b", "-w", "--stat"], ["--ignore-space-at-eol", "-b"], ["-b", "--shortstat"], ["-w", "--stat", "-p"], ["-w", "--stat"], ["-b", "--numstat"], ["-w", "-U0"], ["-w", "-U1"], ["--check"], ["--check"], ["--quiet"], ["--exit-code"], ["--raw"], ["--raw", "--abbrev=10"], ["--summary"], ["--raw", "--numstat", "-z"], ["--raw"], ["--raw", "--no-abbrev", "-z"], ["--raw", "--no-abbrev"], ["--name-only", "-z"], ["--name-status", "-z"], ["--numstat", "-z"], ["--stat", "-p"], ["--raw", "--numstat", "--stat", "--shortstat", "--summary", "-p"], ["--binary"], ["--full-index"], ["--no-abbrev"], ["--no-abbrev", "--raw", "-p"], ["--abbrev=9", "--no-abbrev"], ["--no-abbrev", "--abbrev=9"], ["--abbrev=40"], ["--full-index", "--no-abbrev"], ["--diff-filter=" + r.choice(["Z", "", "*", "az", "MZ"])],
        ["--exit-code", r.choice(["--summary", "--stat", "--shortstat", "--numstat", "--raw", "--name-only", "--name-status"])], ["--exit-code", "--summary", r.choice(["-p", "--stat", "--diff-filter=A"])], ["--quiet", r.choice(["--summary", "--diff-filter=D", "--no-renames"])], ["--abbrev=12"], ["--no-prefix"], ["--no-renames"], ["-M"], ["--stat=60"], ["--name-status", "--diff-filter=" + r.choice(["A", "D", "M", "R", "U", "T", "AMR", "d", "ad"])], ["--name-only", "--diff-filter=ACMR"], ["--diff-filter=M", "--stat"]])
    # Word by word, with what stands between spaces or with a rule for what a word is.
    if r.random() < float(os.environ.get("WORDS", .1)): a[1:1] = r.choice([["--word-diff"], ["--word-diff"], ["--word-diff=porcelain"], ["--word-diff=color"], ["--color-words"], ["--word-diff", "--color"], ["--word-diff=porcelain", "--color"], ["--color-words", "--no-color"], ["--word-diff=none"]]) + r.choice([[], [], [], ["-p"], ["--word-diff-regex=" + r.choice([".", "[a-z]+", "[A-Za-z0-9_]+|[^[:space:]]", "[[:alnum:]]+", "a|ab|b", "[^ ]*", "x*", "^ *[a-z]+", "[0-9]+|[a-z]+[(]?", "\\w+"])], ["-w"], ["-U0"], ["-W"]])
    if r.random() < .05: a[1:1] = ["--color=always", "--ws-error-highlight=" + r.choice(["all", "old", "new", "context", "none", "default", "old,context"])]
    if r.random() < float(os.environ.get("RAW", .03)): a = ["diff", "--raw"] + r.choice([[], ["--abbrev=12"], ["-p"], ["--no-abbrev"]]) + [r.choice(["HEAD", "t0", "t1", "HEAD~1"])] + r.choice([[], ["--", "*.c"]])
    # Lines that went to another place, with and without their spaces.
    if r.random() < float(os.environ.get("MOVED", .08)): a[1:1] = ["--color=always"] + r.choice([["--color-moved"], ["--color-moved=" + r.choice(["plain", "blocks", "zebra", "dimmed-zebra", "default", "no"])], ["--color-moved", "--no-color-moved"], ["-c"][:0]]) + r.choice([[], [], ["--color-moved-ws=" + r.choice(["no", "ignore-space-at-eol", "ignore-space-change", "ignore-all-space", "allow-indentation-change", "ignore-space-change,ignore-all-space"])]])
    if r.random() < .1: a.insert(1, r.choice(["-M90%", "-M5", "-M80%", "-M100%", "--find-renames=30%", "-M99", "-M05", "-M3%"]))
    if r.random() < .06: a[1:1] = r.choice([["-Gx"], ["-G", "= [0-9]+"], ["-Sfoo"], ["-S", "  "], ["-G", "^$"], ["-Snote"], ["-G", "plain|line"]])
    if r.random() < .08: a[1:1] = r.choice([["-W"], ["--function-context", "-U1"], ["--inter-hunk-context=2"], ["-W", "-U0"], ["--inter-hunk-context=5", "-U1"], ["-a"], ["--text"]])
    # What tells by the exit code, and lists that exclude each other.
    if r.random() < float(os.environ.get("CODES", .06)): a[1:1] = r.sample(["--check", "--exit-code", "--check", "--exit-code", "--quiet", "-s", "-w", "-b", "--ignore-blank-lines", "--stat", "--raw", "-p", "--name-only", "--summary", "--abbrev", "-a", "--binary"], r.choice([1, 2, 2, 3]))
    if r.random() < .3: a += ["--"] + [r.choice(NAMES + ["d0", "d1/", "*.c", "very", "nope", ":!d2", "d*/sub"]) for _ in range(r.choice([1, 1, 2]))]
    if r.random() < .06: a += [r.choice(NAMES[:6])] * ("--" not in a) + ["--stat"]
    return a
def worker(seed):
    r = random.Random(seed); end = time.time() + SECS; c = collections.Counter(); bad = []
    while time.time() < end:
        d = tempfile.mkdtemp(prefix="dfuzz."); e = {**ENV, "HOME": d}; n = {**OURS, "HOME": d}
        try:
            make(r, d); fuzz_log.sparse(r, d, e)
            for _ in range(60):
                a = command(r); w, f, x = fuzz_log.around(r, d); j = subprocess.run([BIT, *f, *a], cwd=w, env={**n, **x}, capture_output=True); c["commands"] += 1
                if j.returncode == 97 and not j.stdout and not j.stderr: c["handed over"] += 1; os.environ.get("HANDS") and print("HAND", a, flush=True); continue
                g = subprocess.run(["git", *f, *a], cwd=w, env={**e, **x}, capture_output=True); c["answered"] += 1; fuzz_log.note(c, d, w, f, x); c["diffs"] += g.stdout.count(b"diff --git"); c["hunks"] += g.stdout.count(b"\n@@ "); c["renames"] += g.stdout.count(b"\nrename to ")
                if r.random() < .15:
                    how = r.choice([[], ["--stable"], ["--unstable"], ["--verbatim"]]); one, two = (subprocess.run([x_, "patch-id", *how], cwd=w, env=y_, input=g.stdout, capture_output=True) for x_, y_ in (("git", e), (BIT, n))); c["patch-id"] += 1
                    if (one.returncode, one.stdout, one.stderr) != (two.returncode, two.stdout, two.stderr): c["WRONG"] += 1; bad.append((seed, a, how, one, two)[:5] + (0, [], []))
                # Word by word, git cuts a line off where it has a NUL.
                if b"\0" in j.stdout and any("word" in o for o in a): continue
                if (g.returncode, plain(g.stdout), said(g.stderr)) != (j.returncode, plain(j.stdout), said(j.stderr)) and b"split index with a sparse" not in g.stderr:
                    c["WRONG"] += 1
                    if len(bad) < 4:
                        x, y = g.stdout.split(b"\n"), j.stdout.split(b"\n"); i = next((i for i, (p, q) in enumerate(zip(x, y)) if p != q), min(len(x), len(y)))
                        bad.append((seed, a, g.returncode, j.returncode, g.stderr[:80], j.stderr[:200], x[max(0, i - 3):i + 3], y[max(0, i - 3):i + 3]))
        finally: shutil.rmtree(d)
    return c, bad
if __name__ == "__main__":
    base = int(sys.argv[4]) if len(sys.argv) > 4 else int(time.time())
    with mp.Pool(JOBS) as p: rs = p.map(worker, [base * 100 + i for i in range(JOBS)])
    t = collections.Counter()
    for c, _ in rs: t.update(c)
    print("seed", base, dict(sorted(t.items())), "WRONG", t["WRONG"])
    for _, b in rs:
        for x in b[:2]: print("  ", *x, sep="\n     ")
