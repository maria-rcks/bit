"""packed_damage.py BIT: every single byte of a small packed-refs deleted, cut off at, zeroed and changed in turn, then
commands that read refs, git against ours. Prints the first differences and a count for each command."""
import collections, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
B = os.path.abspath(sys.argv[1]); D = tempfile.mkdtemp(prefix="pdmg."); G = os.environ.get("GIT", "/opt/git-2.47.3/bin/git")
E = {"PATH": "/usr/bin:/bin", "HOME": D, "LANG": "C.UTF-8", "GIT_CONFIG_NOSYSTEM": "1", "GIT_OPTIONAL_LOCKS": "0", "BLOOD_GIT_ORIGINAL": os.path.join(os.path.dirname(os.path.abspath(__file__)), "exit97"),
     **{f"GIT_{w}_{k}": "a" for w in ("AUTHOR", "COMMITTER") for k in ("NAME", "EMAIL")}}
def g(*a, cwd): subprocess.run([G, *a], cwd=cwd, env=E, check=True, capture_output=True)
def make(d):
    os.mkdir(d); g("init", "-q", "-b", "main", cwd=d)
    for i in "123": open(d + "/f", "w").write(i); g("add", "f", cwd=d); g("commit", "-qm", i, cwd=d); g("tag", "v" + i, cwd=d); g("tag", "-a", "-m", "x", "a" + i, cwd=d)
    g("pack-refs", "--all", cwd=d); g("branch", "t", "HEAD~1", cwd=d)
COMMANDS = [["for-each-ref"], ["for-each-ref", "refs/tags"], ["for-each-ref", "refs/heads"], ["rev-parse", "v2"], ["rev-parse", "HEAD"], ["log", "-1", "--format=%s", "a2"], ["status", "-sb"], ["branch", "--show-current"]]
def lane(k, n):
    d = f"{D}/r{k}"; make(d); p = d + "/.git/packed-refs"; keep = open(p, "rb").read(); c = collections.Counter(); bad = []
    for at in range(k, len(keep), n):
        for how in ("deleted", "cut", "zeroed", "changed"):
            x = bytearray(keep)
            if how == "deleted": del x[at]
            elif how == "cut": del x[at:]
            elif how == "zeroed": x[at] = 0
            else: x[at] ^= 1
            open(p, "wb").write(x)
            for a in COMMANDS:
                j = subprocess.run([B, *a], cwd=d, env=E, capture_output=True); w = " ".join(a)
                if j.returncode == 97: c[w, "handed over"] += 1; continue
                r = subprocess.run([G, *a], cwd=d, env=E, capture_output=True)
                same = (r.returncode, r.stdout) == (j.returncode, j.stdout); kind = "same" if same and r.stderr == j.stderr else "git complains, we answer" if r.returncode or same else "WRONG"
                c[w, kind] += 1
                if kind == "WRONG" or kind != "same" and len(bad) < 2: s = keep.rfind(b"\n", 0, at) + 1; bad.append((kind, w, how, at - s, keep[s:keep.find(b"\n", s)][:60], r.returncode, r.stderr[:90], r.stdout[:80], j.stdout[:80]))
    return c, bad
with ThreadPoolExecutor(12) as pool: found = list(pool.map(lambda k: lane(k, 12), range(12)))
t = collections.Counter()
for c, _ in found: t.update(c)
for a in COMMANDS: print(f"{' '.join(a):30}", {k: v for (w, k), v in sorted(t.items()) if w == " ".join(a)})
for x in sorted([x for _, b in found for x in b], key=lambda x: x[0])[:14]: print("  ", *x, sep=" | ")
subprocess.run(["rm", "-rf", D])
