"""Compare complete incremental records in discovery order, with no fallback."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

bit = Path(sys.argv[1]).resolve()
git = os.environ.get("GIT", "/opt/git-2.47.3/bin/git")
stub = Path(__file__).resolve().with_name("exit97")

with tempfile.TemporaryDirectory() as d:
    env = dict(PATH="/usr/bin:/bin", HOME=d, GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="A", GIT_AUTHOR_EMAIL="a@example.org",
               GIT_COMMITTER_NAME="B", GIT_COMMITTER_EMAIL="b@example.org",
               GIT_AUTHOR_DATE="1700000000 -0330", GIT_COMMITTER_DATE="1700000100 +0530")

    def run(program, *args):
        return subprocess.check_output([program, *args], cwd=d, env=env)

    run(git, "init", "-q")
    old = Path(d, "old name")
    old.write_text("".join(f"line {i}\n" for i in range(50)))
    run(git, "add", ".")
    run(git, "commit", "-qm", "root")
    new = Path(d, "new name")
    old.rename(new)
    new.write_text(new.read_text().replace("line 4\n", "edit\n").replace("line 19\n", "extra\nline 19\n"))
    run(git, "add", "-A")
    run(git, "commit", "-qm", "rename and edit")
    for packed in (False, True):
        if packed:
            run(git, "gc", "--quiet")
        for flags in ([], ["--root"], ["-L", "3,25"]):
            args = ["blame", "--incremental", *flags, "HEAD", "--", new.name]
            expected = run(git, *args)
            actual = subprocess.check_output([bit, *args], cwd=d, env={**env, "BLOOD_GIT_ORIGINAL": stub})
            assert actual == expected, (args, packed, actual, expected)

# Random histories: lines that move, are copied and indented anew, files that are renamed and copied, merges, and work on disk.
import random, shutil, time
seconds = float(sys.argv[2]) if len(sys.argv) > 2 else 30
r = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 1)
end = time.time() + seconds
calls = handed = wrong = logs = 0
env = dict(PATH="/usr/bin:/bin", GIT_CONFIG_NOSYSTEM="1", BLOOD_GIT_SLOW="1", BLOOD_GIT_ORIGINAL=str(stub), GIT_AUTHOR_NAME="A Ü", GIT_AUTHOR_EMAIL="a@b", GIT_COMMITTER_NAME="C", GIT_COMMITTER_EMAIL="c@d")
WORDS = ["fn main() {", "}", "return value;", "", "let total = first + second;", "    print(\"hello world\")", "if a { b }", "x", "// a comment that is somewhat longer than others"]
line = lambda: r.choice(WORDS) if r.random() < .5 else f"line {r.randrange(400)} of a file {r.choice('abc')}"
while time.time() < end:
    d = tempfile.mkdtemp(prefix="blame-"); env["HOME"] = d
    git_run = lambda *a, **k: subprocess.run([git, *a], cwd=d, env=env, capture_output=True, **k)
    git_run("init", "-q", "-b", "main")
    names = ["f", "g", "s/h", "ü x"]
    path = lambda n: os.path.join(d, n)
    def load(n): return open(path(n), encoding="utf8").read().split("\n")[:-1] if os.path.isfile(path(n)) else []
    def store(n, lines): os.makedirs(os.path.dirname(path(n)), exist_ok=True); open(path(n), "w", encoding="utf8").write("".join(l + "\n" for l in lines)[:None if r.random() < .95 else -1])
    def edit():
        there = [n for n in names if os.path.isfile(path(n))]
        if not there: store(r.choice(names), [line() for _ in range(r.randrange(1, 30))]); return
        n = r.choice(there); lines = load(n); x = r.random(); i = r.randrange(len(lines) + 1); j = min(len(lines), i + r.randrange(1, 9))
        if x < .2: lines[i:i] = [line() for _ in range(r.randrange(1, 4))]
        elif x < .3: del lines[i:j]
        elif x < .45: part = lines[i:j]; del lines[i:j]; k = r.randrange(len(lines) + 1); lines[k:k] = part
        elif x < .55: lines[i:j] = ["  " + l.strip() for l in lines[i:j]]
        elif x < .75:
            other = r.choice(names); more = load(other); k = r.randrange(len(more) + 1); more[k:k] = lines[i:j]; store(other, more)
            if r.random() < .5 and other != n: del lines[i:j]
        elif x < .82: to = r.choice(names); to != n and os.replace(path(n), (os.makedirs(os.path.dirname(path(to)), exist_ok=True), path(to))[1]); return
        elif x < .88: store(r.choice(names), lines); return
        elif lines: lines[i % len(lines)] = line()
        if lines: store(n, lines)
        else: os.unlink(path(n))
    when = 1700000000
    for k in range(r.randrange(2, 14)):
        for _ in range(r.randrange(1, 4)): edit()
        when += r.choice([0, 60, 86400]); env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = f"{when} +0130"
        git_run("add", "-A"); git_run("commit", "-qm", f"c{k}\n\nbody")
        if r.random() < .2: git_run("checkout", "-q", "-b", f"b{k}", r.choice(["HEAD~1", "HEAD"]))
        elif r.random() < .25: git_run("merge", "-q", "--no-edit", "-Xours", "main") .returncode and git_run("merge", "--abort")
    if r.random() < .3: edit()
    if r.random() < .2: git_run("add", "-A")
    if r.random() < .2: git_run("mv", *r.sample(names, 2)); r.random() < .5 and edit()
    if r.random() < .15: git_run("config", *r.choice([("blame.showEmail", "true"), ("blame.date", "short"), ("blame.blankBoundary", "true"), ("blame.showRoot", "true")]))
    files = [n for n in names if os.path.isfile(path(n))]
    for _ in range(10):
        if not files: break
        a = [o for o, p in (("-w", .3), ("-M", .3), ("-C", .3), ("-C", .2), ("-C", .15), ("-M" + str(r.randrange(60)), .1), ("-C" + str(r.randrange(60)), .1), ("-s", .15), ("-e", .1), ("-n", .15), ("-f", .1), ("-l", .05), ("-b", .05), ("-t", .05), ("--root", .1), ("--abbrev=" + str(r.randrange(4, 41)), .05), ("--date=" + r.choice(["short", "iso", "raw", "unix", "rfc"]), .1), (r.choice(["-p", "--porcelain", "--line-porcelain"]), .4)) if r.random() < p]
        n = r.choice(files if r.random() < .93 else names + ['s', 'nope']); size = len(load(n))
        for _ in range(r.choice([0, 0, 0, 0, 1, 1, 2]) if size else 0): i = r.randrange(1, size + 1); a += ["-L", r.choice([f"{i},{r.randrange(1, size + 2)}", f"{i}", f"{i},+3", f"{i},-2", f",{i}", "/line/,+2", "/line [0-9]*5/", "/comment/,/}/", "^/x/,+1", ":fn", ":l", ":line [0-9]", str(size + 3), "0,1"])]
        a += [r.choice(["HEAD", "HEAD", "main", "HEAD~1"]), "--", n] if r.random() < .5 else [n]
        if r.random() < .05: a = a[:-3] + [r.choice(["HEAD", "zz", "HEAD~40"]), n] if "--" in a else [*a, "HEAD"]
        # Limits, other forms, colours, and the way forward.
        x = r.random(); revs = lambda: r.choice(["HEAD", "HEAD~1", "HEAD~2", "HEAD~4", "main"]); cut = a.index("--") - 1 if "--" in a and a[-2] == "--" and a[a.index("--") - 1] in ("HEAD", "main", "HEAD~1") else None
        if x < .35:
            if cut is not None: del a[cut]
            elif a and a[-1] == n: a[-1:] = ["--", n]
            if len(a) > 1 and a[-2] == "--": a[-2:-2] = r.choice([[f"{revs()}..{revs()}"], [f"{revs()}..HEAD"], [f"{revs()}..HEAD"], [f"^{revs()}", "HEAD"], [f"^{revs()}"], [f"--since={when - 90000}", "HEAD"], [f"--since={when - 90000}"], [f"{revs()}...{revs()}"], [revs(), revs()], ["--reverse", f"{revs()}..HEAD"], ["--reverse", f"{revs()}..{revs()}"], ["--reverse", revs()], ["--reverse", "HEAD~3..HEAD"]])
        if r.random() < .3: a[:0] = r.choice([["-c"], ["-c", "-e"], ["--color-lines"], ["--color-by-age"], ["--color-lines", "--color-by-age"], ["-c", "--color-lines"], ["--first-parent"], ["--first-parent"], ["--incremental"], ["--incremental"], ["--contents", r.choice(files)], ["--contents=" + r.choice(files)]])
        # Without a commit in the way both say the same. Where one is, git has rules of its own.
        if r.random() < .15:
            open(path(".ignore"), "w").write("# style\n" + "".join(git_run("rev-parse", "-q", "--verify", r.choice(["HEAD", "HEAD~1", "HEAD~3", "HEAD~7"]) + "^{commit}").stdout.decode() for _ in range(2)))
            a[:0] = r.choice([["--ignore-rev", revs()], ["--ignore-rev=" + revs()], ["--ignore-revs-file", ".ignore"], ["--ignore-revs-file=.ignore"], ["--ignore-revs-file=", "--ignore-rev", revs()], ["--ignore-rev", "zz"], ["--ignore-revs-file", "nope"]])
        name = "annotate" if r.random() < .05 else "blame"
        # `log -L` takes the same ranges, of several files at once.
        lines = r.random() < .4 and size > 0
        if lines:
            a = []
            for _ in range(r.choice([1, 1, 1, 2, 3])): f = r.choice(files); m = max(1, len(load(f))); i = r.randrange(1, m + 1); j = min(m, i + r.choice([0, 1, 3, 9])); q = r.choice([f"{i},{j}"] * 3 + [f"{i},+2", f"{i}", f",{j}", f"{j},{i}", "/line/,+3", ":fn"]); a += r.choice([[f"-L{q}:{f}"], ["-L", f"{q}:{f}"]])
            a += r.choice([[], ["--oneline"], ["--format=%h %s"], ["--format=format:%s"], ["--graph", "--oneline"], ["--graph"], ["-s", "--oneline"], ["--format=%s", "-p"], ["--pretty=raw"]])
            a += r.choice([[], [], [], ["-2"], ["--reverse"], ["--first-parent"], ["--no-renames"], ["--skip=1"], ["--date-order"], ["HEAD~1"], ["HEAD~3.."], ["--color"], ["--no-prefix"], ["-M90%"], ["--stat"], ["--", "f"], ["--since=1700003000"]])
            a += r.choice([[], [], [], ["-w"], ["-b", "--ignore-blank-lines"], ["--word-diff"], ["--color-words"], ["-W"], ["--patience"], ["--no-merges"], ["--merges"], ["--grep=1"], ["--author=nobody"], ["--until=1700005000"], ["--all"], ["main", "HEAD~1"], ["--branches"], ["--graph", "--reverse"], ["zz"]])
        # The time of day is in what isn't committed yet.
        for again in range(3):
            x, y = [subprocess.run([exe, "log" if lines else name, *a], cwd=d, env=env, capture_output=True) for exe in (git, bit)]
            if x.stdout == y.stdout: break
        # Of two mistakes at once either can be named.
        if x.returncode == y.returncode == 128 and '--reverse' in a and any(o.startswith('--contents') for o in a): continue
        # Git itself fails on some stretches that meet each other.
        if x.returncode < 0: continue
        calls += 1; logs += lines
        if y.returncode == 97:
            handed += 1
            if os.environ.get("HANDS") and x.returncode == 0: (print("HAND", "log" if lines else name, a), os.environ.get("KEEP") and handed < 40 and shutil.copytree(d, f"{os.environ['KEEP']}/h{handed}", symlinks=True))
        elif (x.returncode, x.stdout, x.stderr) != (y.returncode, y.stdout, y.stderr):
            wrong += 1
            if wrong <= int(os.environ.get("SHOW", 3)):
                A, B = x.stdout.decode("utf8", "replace").split("\n"), y.stdout.decode("utf8", "replace").split("\n"); i = next((i for i in range(min(len(A), len(B))) if A[i] != B[i]), min(len(A), len(B)))
                print("DIFF", "log" if lines else name, a, x.returncode, y.returncode, x.stderr[:200], y.stderr[:200]); print("  git ", A[max(0, i - 2):i + 4]); print("  ours", B[max(0, i - 2):i + 4])
                if os.environ.get("KEEP"): shutil.copytree(d, f"{os.environ['KEEP']}/{wrong}", symlinks=True)
    shutil.rmtree(d)
print(f"blame: {calls} calls, {logs} of them log -L, {handed} handed over, {wrong} differ")
