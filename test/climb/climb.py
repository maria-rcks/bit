"""climb.py OURS [--set main|second] [--shape REGEX] [--row REGEX] [--cold] [--runs N] [--out FILE] [--old BIN]: every row, ours and the
opponents' in turn on this machine. Prints a table and appends one JSON line per row to FILE (default ~/climb/results.jsonl).

A row is lost when the fastest opponent is faster than ours by more than the noise. Every tool runs on the same files with a warm cache,
or with --cold after the page cache was dropped (needs sudo). gitoxide and libgit2 print in their own form, so their rows compare the
work, not the bytes; ours is compared with git byte for byte, and `handed` says that git 2.47 gave the answer. --old adds a build of ours.
jj, Sapling (sl) and Game of Trees (got) work on copies of the plain shape, NAME.jj and NAME.sl, because they write into a repository. A
rival's own caches are filled by the first, unmeasured run."""
import argparse, collections, json, os, platform, re, statistics, subprocess, sys, threading, time
P = argparse.ArgumentParser(); P.add_argument("ours"); P.add_argument("--set", default="main"); P.add_argument("--shape", default="."); P.add_argument("--row", default="."); P.add_argument("--cold", action="store_true")
P.add_argument("--runs", type=int, default=15); P.add_argument("--out", default=os.path.expanduser("~/climb/results.jsonl")); P.add_argument("--old"); P.add_argument("--budget", type=float, default=4.0, help="seconds per row and tool"); A = P.parse_args()
H = os.path.expanduser("~/climb"); R = H + "/repos/"; GIT, G98, GIX, LG2 = "/usr/bin/git", H + "/opp/git298/bin/git", H + "/opp/gix/gix", H + "/opp/lg2/build/examples/lg2"
JJ, SL, GOT = [H + "/opp/jj/jj", "--no-pager", "--color=never"], [H + "/opp/sl/sl"], [H + "/opp/got/bin/got"]; STILL = ["--ignore-working-copy"]
NAMES = ["gix", "libgit2", "jj", "sl", "got"]
OURS = os.path.abspath(A.ours); LOG = f"/tmp/climb.handed.{os.getpid()}"; HAND = f"/tmp/climb.original.{os.getpid()}"
open(HAND, "w").write(f'#!/bin/sh\necho x >> {LOG}\nexec {GIT} "$@"\n'); os.chmod(HAND, 0o755)
E = {"PATH": "/usr/bin:/bin", "HOME": H, "LANG": "C.UTF-8", "GIT_CONFIG_NOSYSTEM": "1", "GIT_OPTIONAL_LOCKS": "0", "GIT_PAGER": "cat", "JJ_USER": "c", "JJ_EMAIL": "c", "HGPLAIN": "1"}
# For each shape: a folder with history, a file to blame, a word to look for.
SHAPES = {"main": {"jq": ("src", "src/main.c", "jv_free"), "vite": ("packages/vite/src/node/server", "packages/vite/src/node/build.ts", "createServer"), "t3code": ("apps/server/src/git", "apps/server/src/bin.ts", "useEffect"),
                   "split": ("apps/server/src/git", "apps/server/src/bin.ts", "useEffect"), "linux": ("kernel/sched", "kernel/fork.c", "mutex_lock_interruptible")},
          "second": {"cli": ("pkg/cmd/pr", "pkg/cmd/root/root.go", "NewCmdRoot"), "git": ("builtin", "Makefile", "strbuf_release")}}[A.set]
def rows(folder, file, word):
    second = A.set == "second"
    return {"status": ["status", "--short"], "status long": ["status"] if not second else ["status", "-sb"], "diff": ["diff"] if not second else ["diff", "--stat"], "diff commits": ["diff", "HEAD~3", "HEAD"] if not second else ["diff", "HEAD~7", "HEAD~2"],
            "log": ["log", "--oneline", "-20"] if not second else ["log", "-30"], "log path": ["log", "--oneline", "-20", "--", folder], "log stat": ["log", "-3", "--stat"], "show": ["show", "HEAD"] if not second else ["show", "HEAD~4"],
            "show file": ["show", "HEAD:" + file], "grep": ["grep", "-n", word], "blame": ["blame", file], "ls-files": ["ls-files"], "rev-parse": ["rev-parse", "HEAD"], "diff cached": ["diff", "--cached"], "branch name": ["branch", "--show-current"], "diff raw": ["diff", "--raw", "--no-renames", *(["HEAD~7", "HEAD~2"] if second else ["HEAD~3", "HEAD"])]}
def others(name, folder, file, word):
    x = {"status": [GIX, "status"], "blame": [GIX, "blame", file], "rev-parse": [GIX, "revision", "resolve", "HEAD"], "diff raw": [GIX, "diff", "tree", *(["HEAD~3", "HEAD"] if A.set == "main" else ["HEAD~7", "HEAD~2"])], "ls-files": [GIX, "index", "entries", "--no-attributes"], "show file": [GIX, "cat", "HEAD:" + file]}.get(name)
    l = {"status": [LG2, "status", "--short"], "blame": [LG2, "blame", file], "diff": [LG2, "diff"], "ls-files": [LG2, "ls-files"], "log": [LG2, "log", "--oneline", "-n", "20"] if A.set == "main" else None}.get(name)
    two = A.set == "second"; a, b = ("~7", "~2") if two else ("~3", ""); n = "30" if two else "20"; line = "commit_id.short(9) ++ ' ' ++ description.first_line() ++ '\\n'"
    at = lambda s: "@-" + "-" * int(s[1:] or 0); J = lambda *w: [*JJ, w[0], *STILL, *w[1:]]
    j = {"status": [*JJ, "status"], "diff": [*JJ, "diff", "--git"], "diff commits": J("diff", "--git", "--from", at(a), "--to", at(b)), "log": J("log", "--no-graph", "-r", "::@-", "-n", n, "-T", line), "log path": J("log", "--no-graph", "-r", f'::@- & files("{folder}")', "-n", "20", "-T", line),
         "show": J("show", "--git", at("~4") if two else "@-"), "show file": [*JJ, "file", "show", *STILL, "-r", "@-", file], "blame": [*JJ, "file", "annotate", *STILL, "-r", "@-", file], "ls-files": [*JJ, "file", "list", *STILL, "-r", "@-"], "rev-parse": J("log", "--no-graph", "-r", "@-", "-T", "commit_id")}.get(name)
    s = {"status": [*SL, "status"], "diff": [*SL, "diff", "--git"], "diff commits": [*SL, "diff", "--git", "-r", "." + a, "-r", "." + b], "log": [*SL, "log", "-l", n, "-T", "{node|short} {desc|firstline}\\n"], "log path": [*SL, "log", "-l", "20", folder, "-T", "{node|short}\\n"], "show": [*SL, "show", "--git", ".~4" if two else "."],
         "show file": [*SL, "cat", "-r", ".", file], "blame": [*SL, "blame", file], "ls-files": [*SL, "files"], "rev-parse": [*SL, "whereami"]}.get(name)
    g = {"log": [*GOT, "log", "-s", "-l", n], "log path": [*GOT, "log", "-s", "-l", "20", folder], "show file": [*GOT, "cat", "-P", "-c", "HEAD", file], "blame": [*GOT, "blame", file], "ls-files": [*GOT, "tree", "-R"], "rev-parse": [*GOT, "ref", "-l", "HEAD"]}.get(name)
    return {k: v for k, v in (("gix", x), ("libgit2", l), ("jj", j), ("sl", s), ("got", g)) if v}
def place(k, dir_): return R + (dir_.split(".")[0] + (".jj" if k == "jj" else ".sl") if k in ("jj", "sl", "got") else dir_)
Done = collections.namedtuple("Done", "stdout returncode mb")  # mb: the most memory its largest process held
def run(cmd, d, env):
    if A.cold: subprocess.run(["sudo", "sh", "-c", "sync; echo 3 > /proc/sys/vm/drop_caches"], check=True)
    s = time.perf_counter(); p = subprocess.Popen(cmd, cwd=d, env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL); late = threading.Timer(LIMIT, p.kill); late.start()
    out = p.stdout.read(); _, status, use = os.wait4(p.pid, 0); ms = 1000 * (time.perf_counter() - s); late.cancel(); p.stdout.close(); p.returncode = os.waitstatus_to_exitcode(status)
    if ms >= 1000 * LIMIT: return 1000.0 * LIMIT, None
    return ms, Done(out, p.returncode, use.ru_maxrss / 1024)
LIMIT = 20  # seconds; a tool that needs more isn't run again and counts as that
commit = os.environ.get("CLIMB_COMMIT", "?"); info = {"commit": commit, "machine": next((l.split(":")[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name")), platform.machine()) + f", {os.cpu_count()} cores", "date": time.strftime("%Y-%m-%d %H:%M"), "cold": A.cold, "set": A.set}
print(f"{info['date']}  {commit}  {info['machine']}  {'cold' if A.cold else 'warm'}  median ms\n{'shape':13} {'row':13} {'ours':>8} {'git 2.47':>9} {'git 2.98':>9} {' '.join(f'{k:>8}' for k in NAMES)}  best opponent")
lost = collections.Counter()
for shape, what in SHAPES.items():
    for dir_ in (shape, shape + ".tuned"):
        if not re.search(A.shape, dir_) or not os.path.isdir(R + dir_): continue
        for name, args in rows(*what).items():
            if not re.search(A.row, name): continue
            tools = {"ours": [OURS, *args], "git247": [GIT, *args], "git298": [G98, *args], **others(name, *what)}
            tools = {k: c for k, c in tools.items() if os.path.isdir(place(k, dir_)) and os.path.exists(c[0])}
            if A.old: tools["old"] = [os.path.abspath(A.old), *args]
            t = {k: [] for k in tools}; out = {}; handed = False; spent = collections.Counter(); runs = 3 if A.cold else A.runs
            for k, c in list(tools.items()) if not A.cold else []:
                if run(c, place(k, dir_), E)[1] is None: t[k].append(1000.0 * LIMIT); spent[k] = 1e9
            for i in range(runs):
                for k in (list(tools) if i % 2 == 0 else list(tools)[::-1]):
                    if spent[k] >= 1e9 or len(t[k]) >= 3 and spent[k] > A.budget * 1000: continue
                    env = {**E, "BLOOD_GIT_ORIGINAL": GIT} if k in ("ours", "old") else E; ms, p = run(tools[k], place(k, dir_), env); t[k].append(ms); spent[k] += ms if p else 1e9; out[k] = p
            open(LOG, "w").close(); subprocess.run([OURS, *args], cwd=R + dir_, env={**E, "BLOOD_GIT_ORIGINAL": HAND}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); handed = os.path.getsize(LOG) > 0
            bad = [k for k in NAMES if out.get(k) and out[k].returncode != 0]
            for k in bad: t.pop(k)
            m = {k: statistics.median(v) for k, v in t.items()}; best = min((k for k in m if k not in ("ours", "old")), key=m.get); gain = m[best] / m["ours"]
            q = sorted(t["ours"]); spread = (q[(3 * len(q)) // 4] - q[len(q) // 4]) / m["ours"] / 2; state = "lost" if gain < 1 - max(.03, spread) else "won" if gain > 1 + max(.03, spread) else "even"
            same = not out.get("ours") or not out.get("git247") or out["ours"].stdout == out["git247"].stdout and out["ours"].returncode == out["git247"].returncode; lost[state] += 1
            cell = lambda k, w=8: f"{m[k]:{w}.1f}" if k in m else " " * (w - 1) + "-"
            print(f"{dir_:13} {name:13} {cell('ours')} {cell('git247', 9)} {cell('git298', 9)} {' '.join(cell(k) for k in NAMES)}  {best:8} {gain:5.2f}x {state}{' handed' if handed else ''}{'' if same else ' DIFFERENT'}{f'  old {m[chr(111)+chr(108)+chr(100)]:.1f}' if A.old else ''}", flush=True)
            open(A.out, "a").write(json.dumps({**info, "shape": dir_, "row": name, "ms": {k: round(v, 3) for k, v in m.items()}, "runs": {k: len(v) for k, v in t.items()}, "mb": {k: round(o.mb, 1) for k, o in out.items() if o}, "best": best, "gain": round(gain, 3), "state": state, "spread": round(spread, 3), "handed": handed, "same": same}) + "\n")
print(dict(lost)); os.unlink(LOG); os.unlink(HAND)
