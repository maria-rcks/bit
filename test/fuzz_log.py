"""fuzz_log.py BIT SECONDS JOBS [SEED]: random log, show, rev-list, rev-parse and merge-base commands over random histories.
`exit97` stands in for the original, so only our own answers are compared.
With RANGES=1 it is ranges with paths, and drawings of what a search finds, in one job; RANGES=odd has commits older than their parents. DATES=1 asks what dates mean."""
import collections, multiprocessing as mp, os, random, re, shutil, subprocess, sys, tempfile, time
BIT, SECS, JOBS = os.path.abspath(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3])
ENV = {"PATH": os.path.dirname(os.environ.get("GIT", "/opt/git-2.47.3/bin/git")) + ":/usr/bin:/bin", "LANG": "C.UTF-8", "GIT_OPTIONAL_LOCKS": "0"}
OURS = {**ENV, "BLOOD_GIT_SLOW": "1", "BLOOD_GIT_ORIGINAL": os.path.join(os.path.dirname(os.path.abspath(__file__)), "exit97")}
MSG = ["fix: a thing", "feat(x): add y\n\nBody line one\nline two\n\n- item\n", "\n\n  leading blank\n\nbody", "two line\nsubject\n\nbody\n\n\n", "tab\tin subject\n\n\tindented\tbody", "é naïve — 日本\n\nmore é", "trailing spaces   \n\n  body  \n   \nend  ", "x", "long " * 40, "a\r\n\r\nb\r\n", "", "#hash\n\nSigned-off-by: A B <a@b.c>", "%s %H\n\n100%"]
PEOPLE = [("Ann", "ann@x.org"), ("Bo de Vries", "bo@y.org"), ("Zoë", "z@z"), ("O'Neil Jr.", "o@n.com"), ("a", "")]
FILES = ["a.txt", "src/b.txt", "src/lib/c.txt", "docs/d.md", "e f.txt"]
def ranges(seed, odd):
    """Ranges with paths: which side of a merge is followed, and which merges are shown, beside hidden parents."""
    G=os.path.join(os.path.dirname(os.environ.get("GIT", "/opt/git-2.47.3/bin/git")), "git"); r=random.Random(seed); end=time.time()+SECS; n=hand=bad=0; B=tempfile.mkdtemp(prefix="ranges-"); d=B+"/m"; E={**OURS,"HOME":B,"GIT_CONFIG_NOSYSTEM":"1"}
    def run(x,*a,i=None): return subprocess.run([x,*a],cwd=d,env=E,input=i,capture_output=True)
    while time.time()<end:
        shutil.rmtree(d,ignore_errors=True); os.makedirs(d); run(G,'init','-q','-b','main'); N=r.choice([6,15,40]); t=1700000000; out=[]; trees=[]; files={}
        for k in range(N):
            t+=r.choice([1,60,3600]) if not odd else r.choice([0,1,60,-90]); ps=sorted(set(r.choice(range(max(0,k-6),k)) for _ in range(r.choice([1,1,1,2,2,3]))),reverse=True) if k else []
            if k and r.random()<.04: ps=[]
            r.shuffle(ps); f=dict(trees[r.choice(ps)]) if ps else {}
            if r.random()<.6: f[r.choice('abc')]=str(r.randrange(4))
            trees.append(f); out.append(f'commit refs/heads/b{k}\nmark :{k+1}\ncommitter a <a@b> {t} +0000\ndata 2\nc{k%10}\n'+''.join(('from' if j==0 else 'merge')+f' :{p+1}\n' for j,p in enumerate(ps))+'deleteall\n'+''.join(f'M 100644 inline {x}\ndata {len(v)}\n{v}\n' for x,v in f.items())+'\n')
        if run(G,'fast-import','--quiet','--force',i=''.join(out).encode()).returncode: print('import'); continue
        if r.random()<.3: run(G,'commit-graph','write','--reachable',*r.choice([[],['--changed-paths']]))
        for _ in range(25):
            b=lambda: f'b{int(r.random()**.6*N)}'; w=r.choice([[f'{b()}..{b()}'],[f'{b()}..{b()}'],[f'{b()}...{b()}'],[b(),'^'+b(),'^'+b()],[b(),b(),'^'+b()],[b(),'--not',b(),b()]])
            o=[x for x,p in (('--first-parent',.25),('--topo-order',.15),('--graph',.1),('--reverse',.1),('-3',.1)) if r.random()<p]
            a=[r.choice([['rev-list'],['log','--format=%H %P'],['log','--oneline'],['rev-list','--count']]) ,o,w,['--',*r.sample('abcd',r.choice([1,1,2]))]]; a=sum(a,[])
            # A search leaves holes in a drawing.
            if r.random()<.3: a=['log',r.choice(['--graph','--graph','--graph --date-order']),r.choice(['--oneline','--format=%H','--stat','--format=medium','-p','--color --oneline']),*r.sample(['--no-merges','--merges','--grep=c[0-5]','--grep=c1','--author=a',f'--until={t-3600}',f'--since={t-9000}','-4','--skip=1','--first-parent',*['-S1','-S2','-G[01]','-G3','--diff-filter=A','--diff-filter=M']*(2 if os.environ.get('HOLES') else 1)],r.choice([1,1,2,3])),*r.choice([[],[b()],[b(),b()],['--all'],w]),*r.choice([[],[],['--','a']])]; a=sum((x.split() for x in a),[])
            given=None
            # What commits lead to, and words from the standard input.
            if r.random()<.25 or os.environ.get('OBJECTS'):
                u=w+r.choice([[],[],[],[f'{b()}:'],[f'{b()}:a'],['--all'],['--branches=b1*'],['--glob=heads/b[2-4]'],['--not','--branches=b0']]); a=['rev-list','--objects',*r.sample(['--no-object-names','--count','--reverse','-3','--topo-order','--no-merges'],r.choice([0,0,1]))]
                if r.random()<.4: given=('\n'.join(u)+'\n'+r.choice(['','','--\na\n'])).encode(); a+=r.choice([[],['--not',b()]])+['--stdin']
                else: a+=u+r.choice([[],[],['--','a'],['--','b','c']])
            x,y=run(G,*a,i=given),run(BIT,*a,i=given); n+=1
            if y.returncode==97: hand+=1; os.environ.get('HANDS') and print('HAND',a); continue
            if (x.returncode,x.stdout)!=(y.returncode,y.stdout):
                bad+=1
                if bad<=int(os.environ.get('SHOW',2)): print('DIFF',a,given,x.returncode,y.returncode,x.stderr[-200:],y.stderr[-200:]); print(' git',x.stdout.decode()[:500]); print(' bit',y.stdout.decode()[:500])
            if os.environ.get('KEEP') and bad==1: shutil.copytree(d,os.environ['KEEP']+'/repo',symlinks=True); print(a); return
    shutil.rmtree(B); print(f'ranges with paths: {n} calls, {hand} handed over, {bad} differ')
def dates(seed):
    """What dates mean, in words and numbers, in several time zones: `rev-parse --since` tells."""
    r=random.Random(seed); end=time.time()+SECS; d=tempfile.mkdtemp(prefix="dates-"); G=os.path.join(ENV["PATH"].split(":")[0],"git"); subprocess.run([G,"init","-q",d]); O=BIT
    W=['yesterday','today','now','noon','midnight','tea','last','ago','friday','mon','tuesday','sunday','jan','february','dec','sept','am','pm','one','three','ten','week','weeks','day','days','month','months','year','years','hour','hours','minute','minutes','second','seconds','never','at','the','of','this','next','foo','fri','utc','eleven','sat']
    n=bad=0; N=lambda:str(r.choice([0,1,2,3,5,7,11,12,13,24,25,28,31,32,40,59,60,69,70,75,99,100,2023,2024,2026,1999,2099,1700000000,r.randrange(400)]))
    def one():
        x=r.random(); u=r.choice(['second','minute','hour','day','week','month','year']); c=r.choice([1,2,3,6,10,14,40]); s=r.choice(['','s'])
        if x<.2: return r.choice(['{c}.{u}{s}.ago','{c} {u}{s} ago','{c} {u}{s}','{c}{u}{s}','last {u}','{c}.{u}{s}']).format(c=c,u=u,s=s)
        if x<.4: return time.strftime(r.choice(['%Y-%m-%d','%d.%m.%Y','%m/%d/%Y','%Y/%m/%d','%b %d','%d %b','%b %d %Y','%d %B %Y','%Y-%m-%d %H:%M','%Y-%m-%dT%H:%M:%S','%H:%M','%H:%M:%S','%d.%m.%y','%m/%d','%Y-%m-%d %H:%M:%S +0200','%a, %d %b %Y %H:%M:%S +0000','%Y.%m.%d','%b %d %H:%M','%y-%m-%d','%d-%m-%Y','%A','%Y-%m','%d/%m/%Y']),time.gmtime(time.time()-r.randrange(-15*86400,900*86400)))
        if x<.6: return r.choice(['{a} {b}','{b} {a}','{n}{ap} {b}','{b} {n}{ap}','{b} at {n}:{m}']).format(a=r.choice(W),b=r.choice(['yesterday','last friday','monday','noon','3 days ago','2.weeks.ago','jan 5','tea']),n=r.randrange(1,13),ap=r.choice(['am','pm']),m='%02d'%r.randrange(60))
        return r.choice([' ','.',' ','-',', ']).join(r.choice(W) if r.random()<.65 else N() for _ in range(r.randrange(1,5)))
    C=collections.Counter()
    while time.time()<end:
        q=[one() for _ in range(12)]; tz=r.choice(['UTC','Europe/Madrid','America/New_York','Asia/Kolkata','Pacific/Auckland','America/St_Johns']); E={'PATH':'/usr/bin','HOME':d,'TZ':tz,'GIT_CONFIG_NOSYSTEM':'1','BLOOD_GIT_SLOW':'1'}
        g,o=[subprocess.run([x,'rev-parse',*['--since='+p for p in q]],cwd=d,env=E,capture_output=True) for x in (G,O)]
        a,b=[re.findall(rb'--max-age=(\d+)',z.stdout) for z in (g,o)]
        if len(a)!=len(b):
            for p in q:
                o=subprocess.run([O,'rev-parse','--since='+p],cwd=d,env=E,capture_output=True)
                if not o.stdout: bad+=1; C['none']+=1; bad<12 and print('NONE',tz,repr(p),o.stderr[-80:])
            continue
        for p,x,y in zip(q,a,b):
            n+=1
            # Never and a time, seconds and a month: git makes something of that too.
            if 'never' in p or '1700000000' in p or int(x)>9e10 or int(x)<40000000: continue
            if abs(int(x)-int(y))>2: bad+=1; C['diff']+=1; bad<int(os.environ.get('SHOW',14)) and print('DIFF',tz,repr(p),'git',time.strftime('%F %T',time.gmtime(min(int(x),1e11))),'bit',time.strftime('%F %T',time.gmtime(min(int(y),1e11))))
    print(f'dates: {n} phrases, {bad} differ',dict(C))
    shutil.rmtree(d)
def make(r, d):
    """Writes the history through fast-import, so that dates, merges and messages can be anything."""
    t = 1700000000; out = []; marks = []; content = {}
    skew = r.random() < .3
    for n in range(1, r.choice([2, 8, 25, 60])):
        t += r.choice([0, 0, 1, 60, 5000]); when = t - (r.randrange(100000) if skew and r.random() < .3 else 0)
        m = r.choice(MSG).encode(); a, c = r.choice(PEOPLE), r.choice(PEOPLE); z = r.choice(["+0000", "-0800", "+0530", "+1245", "-0330"])
        parents = [] if not marks or r.random() < .02 else r.sample(marks[-6:], min(len(marks[-6:]), r.choice([1, 1, 1, 1, 2, 2, 3])))
        out.append(f"commit refs/heads/{'main' if n % 3 else r.choice(['side', 'topic/x', 'main'])}\nmark :{n}\nauthor {a[0]} <{a[1]}> {when - r.randrange(5000)} {z}\ncommitter {c[0]} <{c[1]}> {when} {r.choice([z, '+0000'])}\ndata {len(m)}\n".encode() + m + b"\n")
        if parents: out.append(f"from :{parents[0]}\n".encode() + b"".join(f"merge :{p}\n".encode() for p in parents[1:]))
        else: out.append(b"")
        if not parents: out.append(b"deleteall\n")
        for f in r.sample(FILES, r.choice([0, 1, 1, 2])):
            if r.random() < .12: out.append(f'D "{f}"\n'.encode() if " " in f else f"D {f}\n".encode()); continue
            b = "\n".join(str(r.randrange(6)) for _ in range(r.randrange(1, 12))).encode() + b"\n"; q = f'"{f}"' if " " in f else f
            out.append(f"M 100644 inline {q}\ndata {len(b)}\n".encode() + b + b"\n")
        out.append(b"\n"); marks.append(n)
        if r.random() < .1: out.append(f"reset refs/tags/t{n}\nfrom :{n}\n\n".encode())
    if r.random() < .08:  # enough objects for the length of short names to be in question
        n = r.choice([4200, 8300, 16000]); out.append(b"commit refs/heads/bulk\ncommitter x <x> 1690000000 +0000\ndata 1\nb\n" + b"".join(b"M 100644 inline b/%d\ndata %d\n%d\n" % (i, len(str(i)), i) for i in range(n)) + b"\n")
    def g(*a, **k): return subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x", *a], cwd=d, env={**ENV, "HOME": d}, capture_output=True, **k)
    g("init", "-q", "-b", "main"); p = g("fast-import", "--quiet", "--force", input=b"".join(out)); assert p.returncode == 0, p.stderr[:300]
    g("reset", "-q", "--hard", "main"); g("tag", "-a", "note", "-m", "tag") if r.random() < .5 else None
    if r.random() < .5: g("repack", "-adq"); g("pack-refs", "--all")
    if r.random() < .15: g("init", "-q", "--separate-git-dir", d + r.choice(["/.real", "/src/.real"]))
    if r.random() < .3: g("worktree", "add", "-q", "--detach", "wt", "main")
    if r.random() < .25: g("worktree", "add", "-q", "-b", "elsewhere", ".git/wt2", f"main~{r.randrange(3)}"); g("-C", ".git/wt2", "commit", "-qm", "only there", "--allow-empty") if r.random() < .5 else None
    spoken(r, d, {**ENV, "HOME": d}, FILES)
    tuned(r, g); ids = g("rev-list", "--all").stdout.decode().split(); links(r, g, d)
    if r.random() < .15 and ids:  # a history that ends early, as in a shallow clone
        p = os.path.join(d, g("rev-parse", "--git-common-dir").stdout.decode().strip(), "shallow"); open(p, "w").write("".join(i + "\n" for i in r.sample(ids, r.randrange(1, min(4, len(ids)) + 1))))
    return ids, g("for-each-ref", "--format=%(refname:short)").stdout.decode().split() or ["main"]
def tuned(r, g):
    """Now and then git's own ways to be fast: another index format, its caches, commit graphs, several packs."""
    run = g
    def g(*a):  # without a pack there is nothing to index, and that is fine
        try: run(*a)
        except subprocess.CalledProcessError: pass
    if r.random() < .25: g("update-index", "--index-version", r.choice(["4", "4", "3"]))
    if r.random() < .15: g("config", "feature.manyFiles", "true"); g("add", "-u")
    if r.random() < .15: g("config", "core.untrackedCache", r.choice(["true", "true", "keep", "false"])); g("status")
    if r.random() < .15: g("commit-graph", "write", "--reachable", *r.choice([[], ["--changed-paths"], ["--split"]]))
    if r.random() < .2: g("repack", "-dq"); g("multi-pack-index", "write")
def links(r, g, top):
    """Now and then a symbolic link in place of HEAD or another ref, as old versions of git made them."""
    if r.random() > .25: return
    where = lambda *a: os.path.join(top, g("rev-parse", "--git-path", a[0]).stdout.decode().strip())
    for name in r.sample(["HEAD", "refs/heads/alias", "refs/tags/alias2", "refs/heads/main", "refs/heads/side", "refs/remotes/origin/main"], r.choice([1, 1, 2])):
        p = where(name); to = r.choice(["refs/heads/main", "refs/heads/main", "refs/heads/side", "refs/heads/nope", "main"])
        if name == to: continue
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if os.path.lexists(p) and not os.path.isdir(p): os.unlink(p)
        if not os.path.lexists(p): os.symlink(to, p)
    if r.random() < .3: g("symbolic-ref", "HEAD", "refs/heads/alias")
    if r.random() < .3: g("symbolic-ref", r.choice(["refs/heads/main", "refs/heads/points"]), "refs/heads/side")
    p = where("refs/heads/main")
    if r.random() < .2 and os.path.isfile(p) and not os.path.islink(p): x = open(p).read(); open(p, "w").write(r.choice([x.upper(), "", x.strip(), x + "more\n"]))
FRONT = [["-c", "core.fsmonitor=false", "-c", "core.untrackedCache=false"], ["-c", "core.fsmonitor=false", "-c", "sparse.expectFilesOutsideOfPatterns=false", "-c", "core.splitIndex=false", "-c", "splitIndex.sharedIndexExpire=never", "-c", "core.fsync=objects,reference", "-c", "core.fsyncMethod=fsync", "-c", "index.sparse=true"],
    ["-c", "user.name=q"], ["-c", "core.filemode=false"], ["-c", "core.symlinks=false"], ["-c", "core.trustctime=false"], ["-c", "core.checkStat=minimal"], ["-c", "core.ignoreCase=true"], ["-c", "core.fileMode=no", "-c", "core.longpaths=true"], ["-c", "core.splitIndex=true"], ["-c", "core.untrackedCache=true"], ["-c", "core.untrackedCache=keep"], ["-c", "feature.manyFiles=true"], ["-c", "index.version=4"], ["-c", "index.threads=true", "-c", "core.preloadIndex=true"], ["-c", "color.ui=never"], ["-c", "color.ui=always"], ["-c", "core.quotePath=false"], ["-c", "core.quotepath=off"], ["-c", "log.showSignature=false"], ["-c", "core.autocrlf=false"], ["-c", "foo.bar"], ["-c", "foo.bar="], ["-c", "foo.Sub.X y.bar=a \"b\" \\\\ c\nd"], ["-c", "nodot"], ["-c", "a.1b=2"], ["-c", "include.path=/nope"],
    ["--no-pager"], ["-P"], ["--no-optional-locks"], ["-C", ""], ["-C", "nope"], ["-c", "diff.renames=false"], ["-c", "core.bare=true"], ["-c", "status.short=true"], ["-c", "remote.zz.url=q"]]
def around(r, d):
    """Somewhere to start, options before the command, and settings in the environment."""
    dirs = [q for q, s, _ in os.walk(d) if not [s.remove(x) for x in (".git", ".home", ".config", ".real") if x in s] or True]
    w = r.choice(dirs) if r.random() < .5 else d; f = []; x = {}
    if r.random() < .15: t = r.choice(dirs); f += r.choice([["-C", os.path.relpath(t, w)], ["-C", t], ["-C", "..", "-C", os.path.relpath(t, os.path.dirname(w))]])
    for _ in range(r.choice([0, 0, 0, 1, 1, 2])): f += r.choice(FRONT)
    if r.random() < .15:
        k = [("core.fsmonitor", "false"), ("user.name", "env"), ("foo.bar", "from env"), ("core.quotePath", "false"), ("remote.zz.url", "u")]; n = r.randrange(4); x["GIT_CONFIG_COUNT"] = r.choice([str(n)] * 5 + ["", "x", "9"])
        for i in range(n): x[f"GIT_CONFIG_KEY_{i}"], x[f"GIT_CONFIG_VALUE_{i}"] = r.choice(k)
    if r.random() < .08:  # the repository by name, in options or as hooks get it
        at = w if "-C" not in f else None; o = r.choice([d, git_dir(d)] if at is None else [d, git_dir(d), os.path.relpath(git_dir(d), at)]); o = git_dir(d) if o == d else o
        if r.random() < .5: f += ["--git-dir=" + o, *r.choice([["--work-tree=" + d], ["--work-tree", d]] + [[]] * (at == d))]
        else: x["GIT_DIR"] = o; x.update({"GIT_WORK_TREE": d} if at != d or r.random() < .5 else {})
    if r.random() < .05: x["GIT_INDEX_FILE"] = git_dir(d) + "/index"
    if r.random() < .1: x["GIT_CONFIG_GLOBAL"] = r.choice(["/dev/null", "", d + "/.gitmore", "/nope"])
    if r.random() < .1: x["GIT_CONFIG_NOSYSTEM"] = "1"
    return w, f, x
def note(c, d, w, f, x):
    """Counts what an answer of ours had around it."""
    top = subprocess.run(["git", "rev-parse", "--show-prefix"], cwd=w, env={**ENV, "HOME": "/nope"}, capture_output=True).stdout.strip() if w != d else b""
    for k, v in (("in a folder", top), ("with -C", "-C" in f), ("with -c", "-c" in f), ("with GIT_CONFIG_*", x), ("in a worktree", "/wt" in w)): c["~" + k] += bool(v)
def lend(r, d, e):
    """Now and then some or all objects lie in another folder, which lends them, or in two."""
    if r.random() > float(os.environ.get("LENT", .12)): return
    top = os.path.join(d, subprocess.run(["git", "rev-parse", "--git-common-dir"], cwd=d, env=e, capture_output=True, text=True).stdout.strip()); own = top + "/objects"
    if not os.path.isdir(own): return
    share = r.choice([1, 1, .5]); names = []
    for n in range(r.choice([1, 1, 2])):
        far = f"{top}/lender{n}/objects"; os.makedirs(far + "/pack"); os.makedirs(far + "/info"); names.append(r.choice([far, f"../lender{n}/objects"]))
        for x in os.listdir(own):
            if len(x) == 2 and r.random() < share: shutil.move(f"{own}/{x}", f"{far}/{x}")
        packs = {x.rsplit(".", 1)[0] for x in os.listdir(own + "/pack") if x.startswith("pack-")} if not os.path.exists(own + "/pack/multi-pack-index") else ()
        for p in sorted(packs):
            if r.random() < share: [os.rename(f"{own}/pack/{x}", f"{far}/pack/{x}") for x in os.listdir(own + "/pack") if x.startswith(p + ".")]
    # The second is known by the first only.
    if len(names) == 2 and r.random() < .4: open(f"{top}/lender0/objects/info/alternates", "w").write(f"{top}/lender1/objects\n"); names.pop()
    open(own + "/info/alternates", "w").write("# from there\n" + "".join(x + "\n" for x in names))
LANGUAGES = "ada bash bibtex cpp csharp css dts elixir fortran fountain golang html java kotlin markdown matlab objc pascal perl php python ruby rust scheme tex".split()
def spoken(r, d, e, names, often=.15):
    """Now and then attributes files that say what a file is for a diff, in several places that outdo each other, and drivers of the user."""
    if r.random() > float(os.environ.get("ATTRS", often)): return
    top = os.path.join(d, subprocess.run(["git", "rev-parse", "--git-common-dir"], cwd=d, env=e, capture_output=True, text=True).stdout.strip()); folders = sorted({os.path.dirname(n) for n in names if "/" in n})
    say = lambda: r.choice(["diff=" + r.choice(LANGUAGES)] * 6 + ["diff=mine", "diff=mine", "diff=theirs", "diff=nobody", "diff", "-diff", "-diff", "!diff", "binary", "binary", "-binary", "!binary", "text", "-text", "filter=none", "-filter", "-ident", "linguist-generated", "merge=union", "working-tree-encoding=UTF-8", "export-ignore", "whitespace=-trailing-space", "whitespace", "-whitespace", "whitespace=tab-in-indent,tabwidth=4", "!whitespace"])
    where = lambda at: r.choice(["*", "*.c", "*.txt", "f1*", "d0", "/d1/**", "sub/*", r.choice(names).replace(" ", "?").replace('"', "?"), os.path.basename(r.choice(names)).replace(" ", "?").replace('"', "?")])
    for f in r.sample([d + "/.gitattributes"] * 3 + [f"{d}/{x}/.gitattributes" for x in folders] + [top + "/info/attributes"], r.choice([1, 1, 2, 3])):
        if not os.path.isdir(os.path.dirname(f)):
            if not f.startswith(top): continue
            os.makedirs(os.path.dirname(f))
        open(f, "w").write("# what is what\n" + "".join(f"{where(f)} {' '.join(say() for _ in range(r.choice([1, 1, 1, 2, 3])))}\n" for _ in range(r.choice([1, 2, 3, 5]))))
    own = lambda *a: subprocess.run(["git", "config", *a], cwd=d, env=e, capture_output=True)
    if r.random() < .5: own("diff.mine.xfuncname", r.choice(["^(.*[{])$", "!^ \n^[a-z].*", "(if|function) (.*)", "^import.*", "x( = )?[0-9]"]))
    elif r.random() < .3: own("diff.mine.funcname", r.choice(["^\\(.*{\\)$", "^[a-z]"]))
    if r.random() < .4: own("diff.mine.wordregex", r.choice(["[a-z]+", ".", "[^ ]+"]))
    if r.random() < .3: own("diff.theirs.binary", r.choice(["true", "false", "auto"]))
    if r.random() < .15: own("diff." + r.choice(LANGUAGES) + ".xfuncname", "^(.*[{]).*$")
    if r.random() < .1: own("diff.wordregex", "[a-z]+")
    if r.random() < .05: own("diff.mine.textconv", "cat")
def sparse(r, d, e):
    """Now and then a checkout that leaves files out: by patterns or by folders, with some of the files back in place, or by hand."""
    lend(r, d, e)
    if r.random() > float(os.environ.get("SPARSE", .15)): return
    run = lambda *a: subprocess.run(["git", *a], cwd=d, env=e, capture_output=True)
    names = run("ls-files", "-z").stdout.decode(errors="surrogateescape").split("\0")[:-1]
    if not names: return
    tops = sorted({n.split("/")[0] for n in names if "/" in n} | {n.rsplit("/", 1)[0] for n in names if "/" in n}); wild = [c for c in "*?[]\\#! " ]
    if r.random() < .3 and tops: run("sparse-checkout", "set", "--cone", "--skip-checks", *r.sample(tops, r.randrange(1, min(3, len(tops)) + 1)))
    else: run("sparse-checkout", "set", "--no-cone", *r.choice([[], ["/*"]]), *["/" + n for n in r.sample(names + tops, min(len(names), r.randrange(1, 5))) if n[-1:] != " "], *r.choice([[], [], ["*.md"], ["!/" + r.choice(names)], [".git*"]]))
    if r.random() < .3:
        n = r.choice(names)
        try: os.makedirs(os.path.dirname(f"{d}/{n}"), exist_ok=True); open(f"{d}/{n}", "ab").write(r.choice([b"back\n", b"", b"with\r\n"]))
        except OSError: pass
    if r.random() < .15: run("config", *r.choice([["--worktree", "core.sparseCheckout", "false"], ["sparse.expectFilesOutsideOfPatterns", "true"]]))
    if r.random() < .5: run("status")
def git_dir(d): return d + "/.git" if os.path.isdir(d + "/.git") else open(d + "/.git").read().strip()[8:]
def includes(r, d, home):
    """Now and then, files that include others, on conditions too."""
    if r.random() > .4: return
    os.makedirs(home + "/.git-extra", exist_ok=True); real = os.path.realpath(d)
    open(home + "/.git-extra/one", "w").write("[foo]\n\tbar = one\n[include]\n\tpath = two\n[user]\n\tname = one\n"); open(home + "/.git-extra/two", "w").write("[foo]\n\tbar = two\n\tonly = two\n" + r.choice(["", "", "", "[include]\n\tpath = one\n", "[core]\n\tquotePath = false\n"])); open(real + "/.gitmore", "w").write("[foo]\n\tbar = more\n[remote \"inc\"]\n\turl = i\n")
    inc = lambda: r.choice(["[include]\n\tpath = ~/.git-extra/one\n", "[include]\n\tpath = more\n", "[include]\n\tpath = nope\n", "[include]\n\tpath = .git-extra/two\n", "[include]\n\tpath = " + d + "/.gitmore\n", "[include]\n\tpath\n", "[include]\n\tpath = \n", *['[includeIf "%s"]\n\tpath = %s\n' % (c, home + "/.git-extra/two") for c in ("gitdir:" + real, "gitdir:" + real + "/", "gitdir:" + real + "/.git", "gitdir:" + os.path.basename(real) + "/", "gitdir:~/", "gitdir/i:" + real.upper() + "/", "gitdir:/tmp/", "gitdir:/tmp/*/.git", "gitdir:/nope/", "gitdir:**/.git", "gitdir:./x", "onbranch:main", "hasconfig:remote.*.url:x", "what:x")]])
    open(home + "/.gitconfig", "a").write("[foo]\n\tbar = home\n" + inc() + r.choice(["", "[foo]\n\tbar = after\n"]))
    if r.random() < .5: open(git_dir(d) + "/config", "a").write(inc())
def command(r, ids, refs):
    def rev(): 
        b = r.choice(refs + ["HEAD", "HEAD", "@", r.choice(ids), r.choice(ids)[:9]])
        return b + r.choice([""] * 6 + ["~1", "~3", "^", "^2", "^^", "~2^2", "^0", "^{commit}", "^{}", "~", "^{tree}"])
    k = r.random()
    if k < .015: a, b, c = rev(), rev(), rev(); return ["range-diff"] + r.choice([[], [], ["-s"], ["--no-color"], ["--left-only"], ["--creation-factor=%d" % r.choice([20, 90])]]) + r.choice([[f"{a}..{b}", f"{a}..{c}"], [f"{b}...{c}"], [a, b, c], ["HEAD~3..HEAD~1", "HEAD~3..HEAD"]])
    if k < .04:  # what stands on which side, and one file through its names
        two = [r.choice(["", "", "main"]) + "..." + r.choice(["side", "HEAD~2", "topic/x", "main~3^2"])]
        if r.random() < .3: return ["log", "--follow"] + r.choice([[], ["-S3"], ["-G[12]", "--oneline"], ["--oneline"], ["--name-status", "--oneline"], ["-p"], ["--stat", "-3"], ["--skip=1", "--format=%s"], ["--reverse"]]) + ["--", r.choice(FILES)]
        return [r.choice(["log", "rev-list"])] + r.sample(["--left-right", "--cherry-pick", "--cherry-mark", "--left-only", "--right-only", "--no-merges", "--count", "--topo-order", "--date-order", "-3", "--cherry"], r.choice([1, 1, 2, 3])) + two
    if k < .06:
        return ["shortlog"] + r.sample(["-s", "-n", "-e", "-sn", "-sne", "-c", "-w", f"-w{r.choice([12, 20, 33])}", f"-w{r.choice([30, 50])},{r.randrange(9)},{r.randrange(9)}", "--no-merges", "--format=%h %s", "--format=%an", "--group=committer", "--group=author", "--group=format:%as", "-3", "--grep=fix", "--reverse"], r.choice([0, 1, 1, 2, 3])) + r.choice([[rev()], [rev()], ["--all"], [f"{rev()}..{rev()}"], [rev(), "--", r.choice(FILES)], [], ["nope"]])
    if k < .12: return ["merge-base"] + r.choice([[], [], ["--is-ancestor"]]) + [rev(), rev()]
    if k < .25: return ["rev-parse"] + r.choice([[], [], ["--verify"], ["--short"], ["--short=6"], ["--short=12"], ["--abbrev-ref"]]) + r.choice([[rev()], [rev()], ["HEAD"], [rev(), rev()], ["--show-toplevel"], ["nope"]])
    a = [r.choice(["log", "log", "log", "show", "rev-list"])]
    if a[0] != "show": a += r.choice([[f"-{r.randrange(9)}"], ["-n", "4"], ["-n3"], ["--max-count=7"], ["-50"], []])
    if a[0] != "rev-list":
        a += r.choice([[], ["--oneline"], ["--oneline"], ["--format=%h %s"], ["--format=%H%n%an <%ae> %ad%n%cn %cI %ci %cs %ct"], ["--pretty=format:%h|%p|%t|%s"], ["--format=%B"], ["--format=%b%x00"], ["--format="], ["--pretty=fuller"], ["--pretty=short"], ["--pretty=full"], ["--pretty=oneline"], ["--abbrev-commit"], ["--format=%P %T%%"]])
        a += r.choice([[], [], [], ["--stat"], ["--name-only"], ["-p"], ["-s"], ["--name-status"], ["--numstat"], ["--shortstat"], ["-U1"]])
        if r.random() < .15: a += r.choice([["-p", "--word-diff"], ["-p", "--color-words"], ["-p", "--word-diff=porcelain"], ["-p", "--word-diff-regex=[a-z]+"], ["--word-diff"], ["--color-words=."], ["-p", "--word-diff", "--cc"], ["-p", "-m", "--color-words"]])
        a += r.choice([[]] * 6 + [["--reverse"], ["--first-parent"], ["--no-merges"], ["--merges"], ["--skip=2"], ["--max-parents=0"], ["--min-parents=2"]])
        if r.random() < .3: a += r.choice([["--raw"], ["--summary"], ["--stat", "-p"], ["--raw", "-p"], ["--shortstat", "-p"], ["--numstat", "--summary"], ["-z"], ["-z", "--name-only"], ["-z", "--raw"], ["-w"], ["--no-renames"], ["--full-index"], ["--diff-filter=" + r.choice(["A", "D", "M", "R", "AM", "a", "d", "AD"])]])
        if r.random() < .3: a += r.choice([["--decorate"], ["--decorate=full"], ["--format=%h%d"], ["--format=%h %D"], ["--date=short"], ["--date=iso", "--format=%h %ad %cd"], ["--date=" + r.choice(["unix", "raw", "relative", "rfc", "iso-strict", "default", "format:%Y/%m/%d %H:%M"]), "--format=%h %ad"], ["--format=%ar %cr %aD"], ["--format=%C(auto)%h%Creset %C(yellow)%s%C(reset)"]])
        if a[0] == "log" and r.random() < .3: a += r.choice([[f"-S{r.randrange(6)}"], ["-S", r.choice(["1\n2", "3", "00", "nope"])], [f"-G{r.randrange(6)}"], ["-G", r.choice(["^[34]$", "nope", "1|5", "^.$", "0+", "[^0-9]"])]])
        # Less usual ways to search, and what goes with them.
        if a[0] == "log" and r.random() < .08: a += r.choice([["-S[34]", "--pickaxe-regex"], ["-S^3", "--pickaxe-regex", "-i"], ["-S3", "-i"], ["-S3", "--pickaxe-all"], ["-G[12]", "--pickaxe-all"], ["-S3", "-G4"], ["-G3", "--pickaxe-regex"], ["--pickaxe-all"], ["-S3", "-m"], ["-G[12]", "-m", "--first-parent"], ["--diff-filter=M", "-m"], ["--find-object=HEAD:" + r.choice(FILES).replace(" ", "?")], ["--find-object=HEAD~1:a.txt"], ["--find-object=main:src/b.txt"]])
        # What tells by the exit code, and how long names are.
        if r.random() < float(os.environ.get("CODES", .08)): a += r.sample(["--check", "--exit-code", "--check", "--exit-code", "--abbrev=" + r.choice(["4", "8", "12", "40", "2", "99"]), "--no-abbrev", "--abbrev", "-s", "-w", "--ignore-blank-lines", "-m", "--cc", "--raw"], r.choice([1, 1, 2, 3]))
    elif r.random() < .4: a.append("--count")
    elif r.random() < .2: a += r.choice([["--abbrev-commit", "--abbrev=9"], ["--abbrev=9"], ["--no-abbrev", "--abbrev-commit"], ["--abbrev-commit"]])
    if a[0] != "show" and r.random() < .3:
        for _ in range(r.choice([1, 1, 2])): a += r.choice([["--grep=" + r.choice(["fix", "body", "FIX", "^more", "line.*two", "é", "nope", "a.b"])], ["--grep", "feat"], ["-i", "--grep=FIX"], ["-E", "--grep=(fix|feat)"], ["-F", "--grep=feat(x)"], ["--author=" + r.choice(["Ann", "bo@", "^Bo", "org>$", "Zoë", "nope", "ann.*org"])], ["--committer=Ann"], [f"--since={1700000000 + r.randrange(90000)}"], [f"--until=@{1700000000 + r.randrange(90000)}"], ["--since=2023-11-15"], ["--until", "2023-11-15 01:00"], ["--since=2023-11-15T00:30:00Z"], ["--before=2 days ago"], ["--after=yesterday"]])
    if a[0] != "show" and r.random() < .2: a += r.choice([["--graph"], ["--graph"], ["--graph", "--date-order"], ["--topo-order"], ["--date-order"], ["--author-date-order"]])
    if a[0] == "rev-list" and r.random() < .15: a += r.choice([["--parents"], ["--no-walk"], ["--left-right", "--count"]])
    if a[0] != "show" and r.random() < .15: a.append(r.choice(["--all", "--all", "--branches", "--tags", "--remotes"]))
    if a[0] != "show" and r.random() < .1: a.append(f"{rev()}...{rev()}")
    if r.random() < .75: a += r.choice([[rev()], [rev()], [f"{rev()}..{rev()}"], [f"{rev()}..{rev()}"], [f"{rev()}.."], [rev(), "^" + rev()], [rev(), rev()]]) if a[0] != "show" else [rev()]
    if r.random() < .3: a += ["--"] + r.sample(FILES + ["src", "docs/", "*.txt", "nope", ":!src"], r.choice([1, 1, 2]))
    if r.random() < .05 and "--" not in a: a += ["a.txt", "--oneline"]
    return a
def worker(seed):
    r = random.Random(seed); end = time.time() + SECS; c = collections.Counter(); bad = []
    while time.time() < end:
        d = tempfile.mkdtemp(prefix="lfuzz."); e = {**ENV, "HOME": d}; n = {**OURS, "HOME": d}
        try:
            ids, refs = make(r, d); sparse(r, d, {**ENV, "HOME": d})
            for _ in range(80):
                a = command(r, ids, refs); w, f, x = around(r, d); j = subprocess.run([BIT, *f, *a], cwd=w, env={**n, **x}, capture_output=True, stdin=subprocess.DEVNULL); c["commands"] += 1
                if j.returncode == 97 and not j.stdout and not j.stderr: c[a[0] + " handed over"] += 1; os.environ.get("HANDS") and print("HAND", *f, *a); continue
                g = subprocess.run(["git", *f, *a], cwd=w, env={**e, **x}, capture_output=True, stdin=subprocess.DEVNULL); c[a[0] + " answered"] += 1; note(c, d, w, f, x)
                if g.returncode == -6: continue  # git's own mistake, as it says
                if (g.returncode, g.stdout, g.stderr if g.returncode != 129 else g.stderr.split(b"\n")[0]) != (j.returncode, j.stdout, j.stderr if g.returncode != 129 else j.stderr.split(b"\n")[0]):  # how it is used is told in short
                    c["WRONG"] += 1
                    if len(bad) < int(os.environ.get("SHOW", 3)):
                        x, y = g.stdout.split(b"\n"), j.stdout.split(b"\n"); i = next((i for i, (p, q) in enumerate(zip(x, y)) if p != q), min(len(x), len(y)))
                        bad.append((seed, a, g.returncode, j.returncode, g.stderr[:80], j.stderr[:200], len(x), len(y), x[max(0, i - 2):i + 3], y[max(0, i - 2):i + 3]))
        finally: shutil.rmtree(d)
    return c, bad
if __name__ == "__main__" and os.environ.get("DATES"): dates(int(sys.argv[4]) if len(sys.argv) > 4 else 1)
elif __name__ == "__main__" and os.environ.get("RANGES"): ranges(int(sys.argv[4]) if len(sys.argv) > 4 else 1, os.environ["RANGES"] == "odd")
elif __name__ == "__main__":
    base = int(sys.argv[4]) if len(sys.argv) > 4 else int(time.time())
    with mp.Pool(JOBS) as p: rs = p.map(worker, [base * 100 + i for i in range(JOBS)])
    t = collections.Counter()
    for c, _ in rs: t.update(c)
    print("seed", base, dict(sorted(t.items())), "WRONG", t["WRONG"])
    for _, b in rs:
        for x in b[:int(os.environ.get("SHOW", 2))]: print("  ", *x, sep=" | ")
