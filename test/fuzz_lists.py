"""fuzz_lists.py BIT SECONDS JOBS [SEED]: the small listing commands over random repositories, git against ours."""
import collections, multiprocessing as mp, os, random, shutil, subprocess, sys, tempfile, time
import fuzz_log, fuzz_status
from fuzz_log import BIT, SECS, JOBS, ENV, OURS
CONFIG = ['[remote "up"]\n\turl = https://e.org/a.git\n\tfetch = +refs/heads/*:refs/remotes/up/*\n', '[remote "b.c"]\n\turl = ../x y\n\turl = second\n\tpushurl = git@h:p\n', '[remote "p"]\n\turl = z # note\n\tpartialclonefilter = blob:none\n', '[remote "p"]\n\tpromisor = true\n', '[Foo "Sub.X y"]\n\tBar = "a \\"q\\" b" ; c\n\tbar = x\\ty \\\n  more  \n\tempty\n\tblank =\n', '[foo]\n\tbar=1\n', '[remote "nourl"]\n\tfetch = x\n', '[user]\n\tname = "A  B"  \n']
KEYS = ["foo.bar", "Foo.BAR", "foo.Sub.X y.bar", "foo.Sub.X y.blank", "foo.Sub.X y.empty", "foo.sub.x y.bar", "user.name", "remote.up.url", "remote.b.c.url", "core.bare", "nope.x", "nope", "foo.only", "remote.inc.url", "remote.zz.url", "a.b.c", "remote.p.promisor", "core.repositoryformatversion"]
ATOMS = ["refname", "refname:short", "refname:lstrip=2", "refname:rstrip=1", "refname:lstrip=-1", "objectname", "objectname:short", "objectname:short=6", "objecttype", "objectsize", "tree", "numparent", "object", "type", "tag", "author", "authorname",
    "authoremail", "authoremail:trim", "authordate", "authordate:short", "authordate:iso8601", "authordate:iso-strict", "authordate:unix", "authordate:format:%Y-%m", "committerdate", "committerdate:raw", "taggername", "taggerdate", "creator", "creatordate", "creatordate:short", "subject", "subject:sanitize", "body",
    "contents", "contents:subject", "contents:body", "contents:lines=2", "contents:size", "upstream", "upstream:short", "upstream:track", "upstream:track,nobracket", "upstream:trackshort", "symref", "symref:short", "HEAD", "*objectname", "*objecttype", "*subject", "*authorname", "ahead-behind:HEAD", "push", "push:short", "worktreepath", "upstream:remotename", "nope"]
KEYS_ = ["refname", "-refname", "version:refname", "-v:refname", "objectname", "authordate", "-committerdate", "creatordate", "-creatordate", "-taggerdate", "objecttype", "authorname", "objectsize", "-numparent", "subject", "upstream", "nope"]
def table(r, rev):
    def form(): return "".join(r.choice(["%%(%s)" % a, "%%(%s) " % a, "|%%(%s)" % a, "%%(align:12)%%(%s)%%(end)" % a, "%%(if)%%(%s)%%(then)Y%%(else)n%%(end)" % a, "%%(if:equals=main)%%(%s)%%(then)M%%(end)" % a]) for a in r.sample(ATOMS, r.randrange(1, 4))) + r.choice(["", "", "%%", "%0a", "x"])
    o = []
    for _ in range(r.choice([0, 1, 1, 2, 3])): o += r.choice([["--format=" + form()], ["--format=" + form()], ["--format", form()], ["--sort=" + r.choice(KEYS_)], ["--sort", r.choice(KEYS_)], ["--sort=" + r.choice(KEYS_)], ["--contains", rev()], ["--contains=" + rev()], ["--no-contains", rev()], ["--merged", rev()], ["--merged=" + rev()], ["--no-merged", rev()], ["--points-at", rev()], ["--points-at=HEAD"], ["--ignore-case"]])
    k = r.randrange(3)
    if k == 0: return ["for-each-ref", *o, *r.choice([[], [], ["--count=2"], ["--omit-empty"], ["--exclude=refs/tags"]]), *r.choice([[], [], ["refs/heads"], ["refs/tags/*"], ["refs/tags", "refs/heads/main"], ["refs/heads/t*"], ["refs/remotes"], ["refs/heads/[mt]*"], ["heads"]])]
    side = lambda: r.choice([[]] * 6 + [["--column"], ["--column=dense"], ["--column=row"], ["--column=row,dense"], ["--column=plain"], ["--column=auto"], ["--column=never"], ["--no-column"], ["--column=always nodense"], ["--column=foo"]])
    if k < 2 and r.random() < .2: return ["-c", "column." + r.choice(["ui", "branch", "tag"]) + "=" + r.choice(["always", "row", "dense", "auto", "always,dense", "never", "plain"]), r.choice(["branch", "tag"]), *side(), *o]
    if k == 1: return ["branch", *r.choice([[], [], ["-a"], ["-r"], ["-v"], ["-vv"], ["-avv"], ["--list"], ["--all", "-v"], ["-v", "--no-abbrev"], ["-v", "--abbrev=9"]]), *side(), *o, *r.choice([[], [], ["--list", "m*"], ["--list", "t*", "*/*"]])]
    return ["tag", *r.choice([[], ["-n"], ["-n3"], ["-l"], ["--list"], ["-l", "-n2"]]), *side(), *o, *r.choice([[], ["-l", "v*"], ["-l", "*1*", "t*"]])]
def plumbing(r, rev, p):
    """What programs ask."""
    some = lambda l, *n: r.sample(l, r.choice(n or [0, 1, 1, 2]))
    paths = r.choice([[], [], [], ["--", p()], ["--", p(), p()]])
    k = r.randrange(12)
    if k < 3: return ["ls-files", *some(["-m", "-d", "-o", "-c", "-s", "-t", "-z", "--directory", "--exclude-standard", "--full-name", "--deduplicate", "--error-unmatch", "--abbrev", "--exclude=b*", "-u", "-i", "--no-empty-directory", "-co", "--abbrev=5"], 1, 2, 2, 3), *paths]
    if k == 3: return ["show-ref", *some(["--heads", "--tags", "--head", "-d", "-s", "--abbrev", "-q", "--hash=6"]), *r.choice([[], ["main"], ["side", "note"], ["nope"], ["heads/main"], ["--verify", "refs/heads/main"], ["--verify", "refs/heads/nope"], ["--exists", "refs/heads/side"]])]
    if k == 4: return ["describe", *some(["--tags", "--all", "--always", "--long", "--abbrev=0", "--abbrev=9", "--first-parent", "--match=t*", "--exclude=t1*", "--candidates=2", "--contains", "--exact-match"]), *r.choice([[], ["--dirty"], [rev()], [rev(), rev()]])]
    if k == 5: return ["name-rev", *some(["--name-only", "--tags", "--always", "--no-undefined", "--refs=refs/heads/*", "--refs=t*", "--exclude=refs/tags/*"]), rev(), *r.choice([[], [rev()]])]
    if k == 6: return ["cat-file", r.choice(["-t", "-s", "-p", "-e", "blob", "commit", "tree", "tag"]), r.choice([rev(), rev() + ":" + p().rstrip("/"), ":" + p().rstrip("/"), "1" * 40])]
    if k == 7: return ["ls-tree", *some(["-r", "-t", "-d", "-l", "--abbrev", "--abbrev=6", "--name-only", "--object-only", "-z", "--full-tree", "--full-name", "--format=%(objectname) %(objectsize:padded)|%(path)"]), rev(), *r.choice([[], [p()], [p(), p()]])]
    shape = some(["-r", "--name-only", "--name-status", "-p", "--stat", "--numstat", "--abbrev", "-M", "--quiet", "--exit-code", "-z", "--diff-filter=AM", "--shortstat", "-s"])
    if k == 8: return ["diff-tree", *shape, *some(["--root", "--no-commit-id", "--root"]), *r.choice([[rev()], [rev(), rev()], ["HEAD"]]), *paths]
    if k == 9: return ["diff-index", *shape, *r.choice([[], ["--cached"]]), rev(), *paths]
    if k == 10: return ["diff-files", *shape, *paths]
    return r.choice([["count-objects"], ["count-objects", "-v"], ["symbolic-ref", *some(["-q", "--short"]), r.choice(["HEAD", "refs/remotes/origin/HEAD", "refs/heads/main", "nope"])], ["check-ref-format", *some(["--allow-onelevel", "--refspec-pattern"]), r.choice(["a/b", "a", "a..b", "a/*", "a/b.lock", "refs/heads/x", "@"])], ["hash-object", p()], ["var", "GIT_DEFAULT_BRANCH"]])
def command(r, ids, refs, files):
    rev = lambda: r.choice(refs + ["HEAD", "HEAD~1", r.choice(ids), r.choice(ids)[:8], "HEAD^{tree}", "nope"])
    p = lambda: r.choice(files + ["src", "src/", "docs/", "src/lib", "*.txt", "nope", "src/lib/", ".", "src/*", "..", "../", "./", "../a.txt", "lib", "b.txt", "./b.txt", ":/src", ":!b.txt", ":!src"])
    if r.random() < float(os.environ.get("TABLES", .3)): return table(r, rev)
    # A tree without a commit gets the time of day, which may turn between two calls.
    if r.random() < float(os.environ.get("ARCHIVES", .08)): return ["archive", *r.choice([[]] * 4 + [["-v"], ["--prefix=p/"], ["--prefix=" + "long/" * r.randrange(18, 45)], ["--prefix=x"], ["--format=tar"]]), r.choice([rev().replace("^{tree}", ""), "HEAD", "HEAD"]), *r.choice([[], [], [], ["--", p()], [p()], [p(), p()]])]
    if r.random() < .45: return plumbing(r, rev, p)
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
            if r.random() < .3: open(d + "/.gitattributes", "w").write("".join(r.choice(["*.txt", "src", "/src/lib", "docs/", "*", "b.txt", "src/**"]) + r.choice([" export-ignore\n", " export-ignore\n", " -export-ignore\n", " text eol=crlf\n", " -text\n", " !export-ignore\n"]) for _ in range(r.randrange(1, 4)))); subprocess.run(["git", "add", "-f", ".gitattributes"], cwd=d, env=e, capture_output=True); subprocess.run(["git", "-c", "user.name=a", "-c", "user.email=a@b", "commit", "-qm", "rules"], cwd=d, env=e, capture_output=True)
            open(fuzz_log.git_dir(d) + "/config", "a").write("".join(r.sample(CONFIG, r.randrange(5))))
            fuzz_log.includes(r, d, d + "/.home"); inc = os.path.exists(d + "/.home/.gitconfig")
            if r.random() < .3: subprocess.run(["git", "checkout", "-q", "--detach"], cwd=d, env=e)
            if r.random() < .3: subprocess.run(["git", "symbolic-ref", "refs/remotes/origin/HEAD", r.choice(["refs/heads/main", "refs/heads/zz"])], cwd=d, env=e)
            fuzz_status.rules(d, r); [fuzz_status.write(d, fuzz_status.path(r), r) for _ in range(6)]
            fuzz_log.sparse(r, d, e)
            for _ in range(80):
                a = command(r, ids, refs, fuzz_log.FILES); w, f, x = fuzz_log.around(r, d); given = b""; x = {**x, "COLUMNS": str(r.choice([12, 30, 80, 200]))}
                if r.random() < .03: a = ["column", *r.sample(["--padding=" + str(r.randrange(4)), "--width=" + str(r.randrange(60)), "--indent=ab", "--nl=E", "--mode=" + r.choice(["row", "column", "dense", "row,dense", "plain", "never"])], r.randrange(4)), "--mode" + r.choice(["", "=dense", "=row", "=always"])]; given = "".join(r.choice("aé日") * r.randrange(12) + "\n" for _ in range(r.randrange(30))).encode()
                j = subprocess.run([BIT, *f, *a], cwd=w, env={**n, **x}, capture_output=True, input=given); c["commands"] += 1
                if j.returncode == 97 and not j.stdout and not j.stderr: c[a[0] + " handed over"] += 1; "HANDS" in os.environ and print("HAND", *f, *a); continue
                g = subprocess.run(["git", *f, *a], cwd=w, env={**e, **x}, capture_output=True, input=given); c[a[0] + " answered"] += 1; fuzz_log.note(c, d, w, f, x); c["~with includes"] += inc
                # What a remote had promised and can't be had: ours names the object and the reason.
                if b' from promisor remote\n' in j.stderr and (g.returncode, g.stdout) == (j.returncode, j.stdout): continue
                if (g.returncode, g.stdout, g.stderr) != (j.returncode, j.stdout, j.stderr):
                    c["WRONG"] += 1
                    if len(bad) < int(os.environ.get("SHOW", 3)): bad.append((seed, f, a, w[len(d):], x, g.returncode, j.returncode, g.stderr[:80], j.stderr[:150], g.stdout[:200], j.stdout[:200]))
        finally: shutil.rmtree(d, ignore_errors=True)
    return c, bad
if __name__ == "__main__":
    base = int(sys.argv[4]) if len(sys.argv) > 4 else int(time.time())
    with mp.Pool(JOBS) as p: rs = p.map(worker, [base * 100 + i for i in range(JOBS)])
    t = collections.Counter()
    for c, _ in rs: t.update(c)
    print("seed", base, dict(sorted(t.items())), "WRONG", t["WRONG"])
    for _, b in rs:
        for x in b[:int(os.environ.get("SHOW", 2))]: print("  ", *x, sep=" | ")
