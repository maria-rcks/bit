"""reflog expire and delete: ours against git, on logs of branches that were rewritten, reset, renamed and left behind, over half a year.
Output, exit status, the logs themselves and all refs have to be the same. Args: BIN [SECONDS] [SEED]. With BISECT=1: `bisect` instead."""
import os, random, shutil, subprocess, sys, tempfile, time
here = os.path.dirname(os.path.abspath(__file__)); O = os.path.abspath(sys.argv[1]); secs = float(sys.argv[2]) if len(sys.argv) > 2 else 30; r = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 1); G = os.environ.get('GIT', '/usr/bin/git'); end = time.time() + secs
B = tempfile.mkdtemp(prefix='reflog-', dir=os.environ.get('TMPDIR', '/tmp')); E = {'PATH': '/usr/bin:/bin', 'HOME': B, 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_SLOW': '1', 'BLOOD_GIT_ORIGINAL': here + '/exit97', 'LANG': 'C', **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'A'), ('EMAIL', 'a@b'))}}
n = hand = bad = 0; d = B + '/r'
def git(*a): return subprocess.run([G, *a], cwd=d, env=E, capture_output=True)
def state(t): return {os.path.relpath(os.path.join(p, f), t): open(os.path.join(p, f), 'rb').read() for top in ('logs', 'refs', 'worktrees') for p, _, fs in os.walk(t + '/.git/' + top) for f in fs if f != 'index'}
def bisections(seed):
    """`git bisect`: random histories, terms, paths and steps, with every file in `.git` that says how far it has come."""
    n=hand=bad=0; SHOW=int(os.environ.get('SHOW',3)); d=B+'/m'
    E={'PATH':'/usr/bin:/bin','HOME':B,'GIT_CONFIG_NOSYSTEM':'1','BLOOD_GIT_SLOW':'1','BLOOD_GIT_ORIGINAL':here+'/exit97','GIT_EDITOR':'true',**{f'GIT_{w}_{k}':v for w in('AUTHOR','COMMITTER') for k,v in(('NAME','a'),('EMAIL','a@b'))}}
    def run(x,*a,cwd,date=1700900000): return subprocess.run([x,*a],cwd=cwd,env={**E,'GIT_AUTHOR_DATE':f'{date} +0000','GIT_COMMITTER_DATE':f'{date} +0000'},capture_output=True,stdin=subprocess.DEVNULL,timeout=60)
    def state(t):
        s={f:open(f'{t}/.git/{f}',errors='replace').read() for f in ('BISECT_LOG','BISECT_START','BISECT_TERMS','BISECT_NAMES','BISECT_EXPECTED_REV','BISECT_ANCESTORS_OK','BISECT_FIRST_PARENT','BISECT_HEAD','BISECT_RUN','HEAD','logs/HEAD') if os.path.exists(f'{t}/.git/{f}')}
        s['refs']=run(G,'for-each-ref',cwd=t).stdout; s['status']=run(G,'status','--porcelain',cwd=t).stdout; return s
    while time.time()<end:
        r=random.Random(seed); seed+=1; shutil.rmtree(d,ignore_errors=True); os.makedirs(d+'/s'); g=lambda *a,**k: run(G,*a,cwd=d,**k); g('init','-q','-b','main'); t=1700000000; N=r.choice([3,8,20,40]); tips=['main']
        for k in range(N):
            t+=r.choice([0,1,60,3600]); x=r.random(); os.makedirs(d+'/s',exist_ok=True); open(d+'/'+r.choice(['f','g','s/h']),'a').write(f'{k}\n'); g('add','-A'); g('commit','-qm',f'c{k}',date=t)
            if x<.12: b=f'b{k}'; g('checkout','-q','-b',b,r.choice(['HEAD~1','HEAD~2','HEAD'])); tips.append(b) if g('rev-parse','-q','--verify',b).returncode==0 else 0
            elif x<.24: g('checkout','-q',r.choice(tips))
            elif x<.36: g('merge','-q','--no-edit','-Xours',r.choice(tips),date=t).returncode and g('merge','--abort')
        g('checkout','-q',r.choice(tips)); g('tag','-am','x','ann',date=t); ids=g('rev-list','--all').stdout.decode().split(); cur=g('rev-list','HEAD').stdout.decode().split()
        if r.random()<.15: g('checkout','-q','--detach')
        rev=lambda: r.choice([r.choice(cur),r.choice(cur),r.choice(ids),'HEAD','HEAD~1','HEAD~3','ann',r.choice(tips),'nope'] if r.random()<.5 else [r.choice(cur)])
        steps=[]; terms=('bad','good'); x=r.random(); flags=r.choice([[]]*6+[['--first-parent'],['--no-checkout']]); paths=r.choice([[]]*5+[['--','f'],['--','s'],['--','f','g'],['f'],['--','nofile']])
        if r.random()<.15: terms=r.choice([('new','old'),('x','y'),('slow','fast'),('bad','bad'),('start','good')]); flags+=[f'--term-new={terms[0]}',f'--term-old={terms[1]}']
        if x<.55: steps.append(['start',*flags,cur[0] if r.random()<.6 else rev(),*[r.choice(cur[len(cur)//2:]) if r.random()<.7 else rev() for _ in range(r.choice([1,1,1,2]))],*paths])
        elif x<.95: steps+=[['start',*flags,*paths],[terms[0]],[terms[1],r.choice(cur)]]
        for _ in range(r.randint(1,9)):
            y=r.random(); a,b=terms
            steps.append([a] if y<.24 else [b] if y<.48 else ['skip'] if y<.62 else r.choice([['skip',rev(),rev()],['skip',f'{rev()}..{rev()}'],[b,rev(),rev()],[a,rev()],['log'],['terms'],['terms','--term-good'],['view','--oneline'],['view','--stat'],['next'],['good'],['new'],['frob'],['reset'],['reset',rev()],['run','sh','-c',f'test $(cat f g s/h 2>/dev/null | wc -l) -lt {r.randrange(N+2)}'],['run','sh','-c',f'exit {r.choice([0,1,125,128,127,200])}'],['run','sh','-c','test $(($(cat f | wc -l) % 3)) = 0 && exit 125; exit 1'],['run','./nope'],['start'],['replay','../LOG'],['bad','a','b'],['log','x']]))
        sides=[]
        for q in 'go': shutil.copytree(d,f'{B}/{q}',symlinks=True); run(G,'update-index','-q','--refresh',cwd=f'{B}/{q}')
        open(B+'/LOG','w').write(''); dirty=r.random()<.08; log=[]
        if dirty: [open(f'{B}/{q}/f','a').write('mine\n') for q in 'go']
        for a in steps:
            got=[]
            for q,x in (('g',G),('o',O)): p=run(x,'bisect',*a,cwd=f'{B}/{q}'+('/s' if len(a)%5==4 and os.path.isdir(f'{B}/{q}/s') and a[0]!='replay' else '')); c=lambda b:b.replace(f'{B}/{q}'.encode(),b'T'); got.append((p.returncode,c(p.stdout),c(p.stderr),state(f'{B}/{q}')))
            n+=1; log.append(a); X,Y=got
            if Y[0]==97: hand+=1; os.environ.get('HANDS') and print('HAND',a); break
            if X[3].get('BISECT_LOG') and r.random()<.5: open(B+'/LOG','w').write(X[3]['BISECT_LOG'])
            # After a range git takes what leads to its start for good, for this one step, and can then name a wrong commit.
            if X!=Y and a[0]=='skip' and any('..' in z for z in a): break
            # Of a commit that is both good and bad git can say something else when others are of the same second.
            if X!=Y and b' was both ' in Y[1] and b'are not ancestors' in X[2]: break
            if X!=Y:
                bad+=1
                if bad<=SHOW:
                    print('DIFF seed',seed-1,[' '.join(z) for z in log],'rc',X[0],Y[0])
                    for w,i in (('out',1),('err',2)):
                        if X[i]!=Y[i]: print('  ',w,'git',X[i][-500:],'\n      ','bit',Y[i][-500:])
                    for k in {**X[3],**Y[3]}:
                        if X[3].get(k)!=Y[3].get(k): print('  ',k,'git',repr(X[3].get(k))[-420:],'\n      ','bit',repr(Y[3].get(k))[-420:])
                break
        for q in 'go': shutil.rmtree(f'{B}/{q}')
    print(f'bisect: {n} calls, {hand} handed over, {bad} differ')
if os.environ.get('BISECT'): bisections(int(sys.argv[3]) if len(sys.argv) > 3 else 1); shutil.rmtree(B); sys.exit()
while time.time() < end:
    os.mkdir(d); git('init', '-q', '-b', 'main'); now = int(time.time()); at = now - 200 * 86400 + 40000
    for k in range(r.randrange(3, 16)):
        at = min(now - 50, at + r.randrange(1, 30) * 86400); E['GIT_AUTHOR_DATE'] = E['GIT_COMMITTER_DATE'] = f'{at} +0000'
        open(d + '/f', 'a').write(f'{k}\n'); git('add', '-A'); git('commit', '-qm', f'c{k}'); x = r.random()
        if x < .2: git('commit', '-q', '--amend', '-m', f'again {k}')
        elif x < .35: git('reset', '-q', '--hard', 'HEAD~1')
        elif x < .5: git('checkout', '-q', '-b', f'b{k}', r.choice(['HEAD', 'HEAD~1']))
        elif x < .6: git('checkout', '-q', 'main')
        elif x < .68: open(d + '/f', 'a').write('w\n'); git('stash', '-q')
        elif x < .74: git('branch', '-m', f'n{k}')
        elif x < .8: git('pack-refs', '--all')
        # Of several git takes them as they lie in their folder.
        elif x < .84 and not os.path.exists(d + '/.git/worktrees'): git('worktree', 'add', '-q', '--detach', f'{d}/.git/w{k}')
    if r.random() < .15: git('config', r.choice(['gc.reflogExpire', 'gc.reflogExpireUnreachable']), r.choice(['never', '20.days', '60 days ago', 'now']))
    if r.random() < .1: git('update-ref', 'refs/heads/blob', git('rev-parse', 'HEAD:f').stdout.decode().strip(), '--create-reflog')
    if r.random() < .1: open(d + '/.git/logs/HEAD', 'a').write(r.choice(['junk\n', '1' * 40 + ' ' + '2' * 40 + ' A <a@b> 1 +0000\n']))
    refs = git('for-each-ref', '--format=%(refname:short)').stdout.decode().split() + ['HEAD']; when = lambda: r.choice(['now', 'all', 'never', '10.days', '30.days.ago', '90.days', '100 days ago', '2.weeks.ago'])
    for _ in range(6):
        some = lambda: [o for o, p in (('--rewrite', .3), ('--updateref', .3), ('--verbose', .4), (r.choice(['-n', '--dry-run']), .15)) if r.random() < p]
        if r.random() < .5: a = ['expire', *some(), *[o for o, p in (('--expire=' + when(), .6), ('--expire-unreachable=' + when(), .5), ('--stale-fix', .05)) if r.random() < p], *(r.choice([['--all'], ['--all'], ['--all', '--single-worktree']]) if r.random() < .6 else r.sample(refs, min(len(refs), r.randrange(1, 3))) + r.choice([[], [], [], ['nope']]))]
        else: a = ['delete', *some(), *[f'{r.choice(refs)}@{{{r.choice([0, 0, 1, 1, 2, 3, 5, 99, "20.days.ago", "3.days.ago", "yesterday"])}}}' for _ in range(r.choice([1, 1, 1, 2]))], *r.choice([[], [], [], [], [], ['main'], ['nope@{0}'], ['@{1}']])]
        got = []
        for exe in (G, O):
            t = B + '/t'; shutil.copytree(d, t, symlinks=True); z = subprocess.run([exe, 'reflog', *a], cwd=t, env=E, capture_output=True); got.append((z.returncode, z.stdout, z.stderr, state(t))); shutil.rmtree(t)
        n += 1; x, y = got
        if y[0] == 97: hand += 1; os.environ.get('HANDS') and print('HAND', a); continue
        if x != y:
            bad += 1
            if bad <= int(os.environ.get('SHOW', 3)): print('DIFF', a, x[:1] + x[2:3], y[:1] + y[2:3], [l for l in zip(x[1].split(b'\n'), y[1].split(b'\n')) if l[0] != l[1]][:4]); [print('  ', k, '\n   git ', x[3].get(k, b'')[-400:], '\n   ours', y[3].get(k, b'')[-400:]) for k in sorted({*x[3], *y[3]}) if x[3].get(k) != y[3].get(k)][:2]
    shutil.rmtree(d)
print(f'reflog: {n} calls, {hand} handed over, {bad} differ'); shutil.rmtree(B)
