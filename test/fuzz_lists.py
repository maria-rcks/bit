"""fuzz_lists.py BIT SECONDS JOBS [SEED]: the small listing commands over random repositories, git against ours."""
import collections, multiprocessing as mp, os, random, shutil, subprocess, sys, tempfile, time
import fuzz_log, fuzz_status
from fuzz_log import BIT, SECS, JOBS, ENV, OURS
CONFIG = ['[remote "up"]\n\turl = https://e.org/a.git\n\tfetch = +refs/heads/*:refs/remotes/up/*\n', '[remote "b.c"]\n\turl = ../x y\n\turl = second\n\tpushurl = git@h:p\n', '[remote "p"]\n\turl = z # note\n\tpartialclonefilter = blob:none\n', '[remote "p"]\n\tpromisor = true\n', '[Foo "Sub.X y"]\n\tBar = "a \\"q\\" b" ; c\n\tbar = x\\ty \\\n  more  \n\tempty\n\tblank =\n', '[foo]\n\tbar=1\n', '[remote "nourl"]\n\tfetch = x\n', '[user]\n\tname = "A  B"  \n']
KEYS = ["foo.bar", "Foo.BAR", "foo.Sub.X y.bar", "foo.Sub.X y.blank", "foo.Sub.X y.empty", "foo.sub.x y.bar", "user.name", "remote.up.url", "remote.b.c.url", "core.bare", "nope.x", "nope", "foo.only", "remote.inc.url", "remote.zz.url", "a.b.c", "remote.p.promisor", "core.repositoryformatversion"]
def command(r, ids, refs, files):
    rev = lambda: r.choice(refs + ["HEAD", "HEAD~1", r.choice(ids), r.choice(ids)[:8], "HEAD^{tree}", "nope"])
    p = lambda: r.choice(files + ["src", "src/", "docs/", "src/lib", "*.txt", "nope", "src/lib/", ".", "src/*", "..", "../", "./", "../a.txt", "lib", "b.txt", "./b.txt", ":/src", ":!b.txt", ":!src"])
    k = r.randrange(9)
    if k == 0: return ["ls-files", *r.choice([[], [], ["-z"], ["-s"], ["--stage", "-z"], ["-c"], ["-o", "--exclude-standard"], ["--others", "--exclude-standard", "-z"], ["-m"]]), *r.choice([[], [], ["--", p()], [p()], [p(), p()]])]
    if k == 1: return ["ls-tree", *r.choice([[], ["-r"], ["-r", "--name-only"], ["--name-only"], ["-d"], ["-d", "--name-only"], ["-z"], ["-r", "-z"], ["--full-tree"], ["--full-name", "-r"], ["-r", "--name-only", "--full-tree"]]), rev(), *r.choice([[], [], [p()], ["--", p()], [p(), p()]])]
    if k == 2: return ["cat-file", r.choice(["-t", "-s", "-p", "-p", "-e", "blob", "commit", "tree", "tag"]), r.choice([rev(), rev() + ":./" + p(), rev() + ":../" + p(), rev() + ":" + p().rstrip("/"), rev() + ":"])]
    if k == 3: return r.choice([["remote"], ["remote", "-v"], ["remote", "-v"], ["remote", "get-url", r.choice(["up", "b.c", "p", "nope"])]])
    if k == 4: return ["for-each-ref", *r.choice([[], ["--format=%(refname)"], ["--format=%(objectname) %(refname)"], ["--format=%(refname:short)"], ["--count=3"], ["--sort=refname", "--format=x%(objecttype)y"]]), *r.choice([[], [], ["refs/heads"], ["refs/heads/"], ["refs/tags/*"], ["refs/tags", "refs/heads/main"], ["refs/heads/t*"], ["refs/heads/main"], ["refs/heads/ma"], ["refs/remotes"], ["refs/heads/**"]])]
    if k == 5: return ["config", *r.choice([["--get"], []]), r.choice(KEYS)]
    if k == 6: return r.choice([["branch", "--show-current"], ["symbolic-ref", "HEAD"], ["symbolic-ref", "--short", "HEAD"], ["rev-parse", "--abbrev-ref", "HEAD"], ["rev-parse", "--show-toplevel"], ["rev-parse", "--is-inside-work-tree"], ["rev-parse"] + r.choice([[], ["--path-format=absolute"]]) + r.sample(["--show-toplevel", "--show-prefix", "--show-cdup", "--git-dir", "--git-common-dir", "--absolute-git-dir", "--is-inside-git-dir", "--is-bare-repository", "--is-shallow-repository", "--is-inside-work-tree"], r.choice([1, 1, 2, 4])) + r.choice([[], [], ["--git-path", r.choice(["index", "HEAD", "hooks", "MERGE_HEAD"])]]) + r.choice([[], [], ["--verify", "--quiet", rev()], [rev()]])])
    return r.choice([["ls-files"], ["rev-parse", "HEAD"], ["log", "--oneline", "-3"], ["show", "HEAD:a.txt"]])
def worker(seed):
    r = random.Random(seed); end = time.time() + SECS; c = collections.Counter(); bad = []
    while time.time() < end:
        d = tempfile.mkdtemp(prefix="ffuzz."); e = {**ENV, "HOME": d + "/.home"}; n = {**OURS, "HOME": d + "/.home"}
        try:
            ids, refs = fuzz_log.make(r, d); os.makedirs(d + "/.home", exist_ok=True); open(fuzz_log.git_dir(d) + "/info/exclude", "a").write("/.home\n")
            open(fuzz_log.git_dir(d) + "/config", "a").write("".join(r.sample(CONFIG, r.randrange(5))))
            fuzz_log.includes(r, d, d + "/.home"); inc = os.path.exists(d + "/.home/.gitconfig")
            if r.random() < .3: subprocess.run(["git", "checkout", "-q", "--detach"], cwd=d, env=e)
            if r.random() < .3: subprocess.run(["git", "symbolic-ref", "refs/remotes/origin/HEAD", r.choice(["refs/heads/main", "refs/heads/zz"])], cwd=d, env=e)
            fuzz_status.rules(d, r); [fuzz_status.write(d, fuzz_status.path(r), r) for _ in range(6)]
            for _ in range(80):
                a = command(r, ids, refs, fuzz_log.FILES); w, f, x = fuzz_log.around(r, d)
                j = subprocess.run([BIT, *f, *a], cwd=w, env={**n, **x}, capture_output=True); c["commands"] += 1
                if j.returncode == 97: c[a[0] + " handed over"] += 1; continue
                g = subprocess.run(["git", *f, *a], cwd=w, env={**e, **x}, capture_output=True); c[a[0] + " answered"] += 1; fuzz_log.note(c, d, w, f, x); c["~with includes"] += inc
                if (g.returncode, g.stdout, g.stderr) != (j.returncode, j.stdout, j.stderr):
                    c["WRONG"] += 1
                    if len(bad) < 3: bad.append((seed, f, a, w[len(d):], x, g.returncode, j.returncode, g.stderr[:80], j.stderr[:150], g.stdout[:200], j.stdout[:200]))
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
