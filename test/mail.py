"""Commits as mails and back: `format-patch` with random options, then `am` of git's mails onto branches where they fit, clash or are there already,
with --continue, --skip, --abort and --quit. Files, words, commits, reflogs and what is left in `.git/rebase-apply` are compared. Binary patches count by
what is packed in them. There is no other git to help. Args: BIN [SECONDS] [SEED]. SHOW differences are printed."""
import os, random, subprocess, sys, tempfile, shutil, time
here = os.path.dirname(os.path.abspath(__file__)); O = os.path.abspath(sys.argv[1]); secs = float(sys.argv[2]) if len(sys.argv) > 2 else 40; seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1; G = os.environ.get('GIT', '/usr/bin/git'); r=random.Random(seed); end=time.time()+secs; n=bad=hand=ams=0; H={}
B = tempfile.mkdtemp(prefix='mail-', dir=os.environ.get('TMPDIR', '/tmp')); T = here + '/exit97'
E={'PATH':'/usr/bin:/bin','HOME':B,'GIT_CONFIG_NOSYSTEM':'1','BLOOD_GIT_SLOW':'1','BLOOD_GIT_ORIGINAL':T,'LANG':'C.UTF-8','GIT_AUTHOR_NAME':'A U Thor','GIT_AUTHOR_EMAIL':'a@b','GIT_COMMITTER_NAME':'C O Mitter','GIT_COMMITTER_EMAIL':'c@d','GIT_AUTHOR_DATE':'1700000000 +0200','GIT_COMMITTER_DATE':'1700000100 +0000'}
W=['fix','add','the','a/b','c...d','"quoted"','Größe','日本語','x_y','=?','=','(scope):','foo.bar','--','-','[PATCH]','<tag>','@name','very','longwordthatgoeson'*3,'é','tab\tin','two  spaces','#12','.','ends.','%s','’','feat!:']
import base64, re, zlib
def plain(t):
    # What is packed can be packed in several ways.
    def un(m):
        raw=b''
        for l in m[2].split(b'\n')[:-1]: raw+=base64.b85decode(l[1:]+b'')[:(l[0]-64 if l[0]<91 else l[0]-70)]
        return b'literal '+m[1]+b'\n'+repr(zlib.decompress(raw)).encode()+b'\n\n'
    return re.sub(rb'literal (\d+)\n((?:[A-Za-z][^\n]+\n)+)\n',un,t)
def words(k): return ' '.join(r.choices(W,k=k))
while time.time()<end:
    d=tempfile.mkdtemp(prefix='fc-',dir=B); g=lambda *a,**k: subprocess.run([G,*a],cwd=d,env={**E,**k},check=True,capture_output=True); g('init','-q','-b','main'); files={f'f{i}':[str(r.randrange(99)) for _ in range(r.randrange(1,30))] for i in range(4)}
    N=r.randrange(2,7)
    for c in range(N):
        for _ in range(r.randrange(0,3)):
            f=r.choice(list(files)); k=r.random()
            if k<.5: files[f][r.randrange(len(files[f]))]=words(2)
            elif k<.7: files['sub/'+f.split('/')[-1]+'x']=files.pop(f)
            elif k<.8 and len(files)>1: files.pop(f)
            else: files[r.choice(['new'+str(c),'dir/ü'+str(c),'a very long name of a file that takes room'+str(c)])]=[words(3)]
        for x in os.listdir(d): x!='.git' and (shutil.rmtree(d+'/'+x) if os.path.isdir(d+'/'+x) else os.unlink(d+'/'+x))
        for f,t in files.items():
            if any(q.startswith(f+'/') for q in files): continue
            os.makedirs(os.path.dirname(d+'/'+f),exist_ok=True); open(d+'/'+f,'w').write('\n'.join(t)+r.choice(['\n','\n','']))
        if r.random()<.2: open(d+'/bin','wb').write(r.randbytes(50)+b'\0')
        g('add','-A'); m=words(r.randrange(1,14)) or 'x'
        for _ in range(r.randrange(0,3)): m+='\n\n'+'\n'.join(words(r.randrange(1,7)) for _ in range(r.randrange(1,3)))
        if r.random()<.15: m+='\n\nSigned-off-by: C O Mitter <c@d>'
        g('commit','-qm',m,'--allow-empty',GIT_AUTHOR_NAME=r.choice(['A U Thor','A U Thor','Jörg X. Y','Dr. O"B','Long Name That Goes On And On Until It Is Much Too Long For One Line Of A Mail']))
    os.makedirs(d+'/in',exist_ok=True)
    for _ in range(7):
        o=[r.choice(['-1','-2','-3','HEAD~1','HEAD~2','HEAD~2..HEAD~1','HEAD~1..','--root','^HEAD~2','-1','nope'])]
        for x,p in (['-n',.15],['-N',.1],['-k',.06],['-s',.15],['-v2',.12],['-v',.0],['--cover-letter',.25],['--suffix=.txt',.05],['--start-number=7',.1],['--subject-prefix=PATCH net-next',.08],['--subject-prefix=',.05],['--rfc',.07],['--zero-commit',.05],['--no-stat',.07],['-p',.07],['-U1',.07],['--full-index',.05],['--no-signature',.05],['--signature=me',.05],['--from',.08],['--from=X Ÿ <x@y>',.05],['--to=a@b',.07],['--to=c@d',.04],['--cc=e',.05],['--add-header=X-Y: z',.04],['--in-reply-to=<q@w>',.06],['--numbered-files',.05],['-q',.05],['--filename-max-length=30',.05],['--stat=60',.04],['--no-renames',.05],['--stat',.03],['--summary',.03],['--no-thread',.03]):
            if r.random()<p: o.append(x)
        where=r.choice(['','sub']); w=r.choice([['--stdout'],['-o','OUT'],['-o','OUT/deep/er'],['-o../OUT'] if 0 else ['-o','./OUT/'],[]]); r.shuffle(o)
        c=[*r.choice([[],[],[],['-c','format.signOff=true'],['-c','format.numbered=true'],['-c','format.signature=sig'],['-c','format.suffix=.p'],['-c','format.subjectPrefix=X'],['-c','diff.renames=false'],['-c','core.quotepath=false'],['-c','format.outputDirectory=OD'],['-c','format.from=true']])]
        paths=r.choice([[],[],[],[],['--','f1'],['--','sub']]); a=[*c,'format-patch',*o,*w,*paths]; R=[]
        for exe in (G,O):
            z=subprocess.run([exe,*a],cwd=d+'/in',env=E,capture_output=True); t={}
            for p,_,fs in os.walk(d+'/in'):
                for f in fs: t[os.path.relpath(p+'/'+f,d)]=plain(open(p+'/'+f,'rb').read())
            for x in os.listdir(d+'/in'): (shutil.rmtree if os.path.isdir(d+'/in/'+x) else os.unlink)(d+'/in/'+x)
            R.append((z.returncode,plain(z.stdout),z.stderr,t))
        n+=1
        if R[1][0]==97: hand+=1; H[' '.join(a)[:80]]=1; continue
        if R[0]!=R[1]:
            bad+=1
            if bad<=int(os.environ.get('SHOW',3)):
                print('DIFF',a,R[0][0],R[1][0],R[0][2][:200],R[1][2][:200])
                for x,y in [(R[0][1],R[1][1]),*((R[0][3].get(k,b''),R[1][3].get(k,b'')) for k in sorted({*R[0][3],*R[1][3]}))]:
                    if x!=y: A,Bb=x.split(b'\n'),y.split(b'\n'); i=next((i for i in range(min(len(A),len(Bb))) if A[i]!=Bb[i]),min(len(A),len(Bb))); print('  git :',b'\n        '.join(A[max(0,i-2):i+3]).decode('utf8','replace')); print('  ours:',b'\n        '.join(Bb[max(0,i-2):i+3]).decode('utf8','replace')); break
    # Onto a branch of their own.
    k=r.randrange(1,N+1); base=f'HEAD~{k}' if k<N else None
    if base:
        mails=d+'.mails'; os.mkdir(mails); names=g('format-patch','-o',mails,'--binary',*r.choice([[],[],['-n'],['-k'],['--no-renames'],['-U1'],['--no-stat'],['--full-index']]),base).stdout.decode().split()
        if r.random()<.4: open(mails+'/all','wb').write(b''.join(open(x,'rb').read() for x in names)); names=[mails+'/all']
        g('checkout','-q','-b','onto',base); K=r.random()
        if K<.6:
            for _ in range(r.randrange(1,3)):
                fs=[f for f in g('ls-files','-z').stdout.decode().split('\0') if f and f!='bin']
                if fs: f=r.choice(fs); L=open(d+'/'+f,newline='').read().split('\n'); L[r.randrange(len(L))]=r.choice(['mine','other '+str(r.randrange(9))]); open(d+'/'+f,'w',newline='').write('\n'.join(L))
            K<.5 and g('commit','-qam','mine','--allow-empty')
        elif K<.75: g('cherry-pick','--allow-empty','--keep-redundant-commits',f'main~{r.randrange(k)}') if subprocess.run([G,'cherry-pick','--allow-empty',f'main~{k-1}'],cwd=d,env=E,capture_output=True).returncode else None
        o=[x for x,p in (('-3',.5),('-s',.15),('-k',.1),('--keep-non-patch',.07),('-q',.1),('-c',.05),('--committer-date-is-author-date',.07),('--whitespace=fix',.05),('--reject',.05),('--ignore-whitespace',.05),('--no-verify',.05),('--empty=keep',.1),('--empty=drop',.1),('--no-3way',.03)) if r.random()<p]
        if '--reject' in o and '-3' in o: o.remove('--reject')
        steps=[['am',*o,*names]]+[r.choice([['am','--skip'],['am','--skip'],['am','--abort'],['am','--continue'],['ADD'],['ADD'],['am','--quit'],['am','--allow-empty'],['am','--show-current-patch=diff'],['am','--resolved','-q'],['EDIT']]) for _ in range(5)]; R=[]
        c=r.choice([[],[],[],['-c','am.threeWay=true'],['-c','am.messageid=true'],['-c','advice.mergeConflict=false'],['-c','merge.conflictStyle=diff3']])
        # git writes a file again that it rejects a change of, and then takes it for changed.
        if '--reject' in o and 'am.threeWay=true' in c: c=[]
        for exe in (G,O):
            t=d+'.am'; shutil.copytree(d,t,symlinks=True); all=[]
            for x in steps:
                if not all or os.path.exists(t+'/.git/rebase-apply'):
                    if x[0]=='ADD':
                        for f in subprocess.run([G,'diff','--name-only','--diff-filter=U','-z'],cwd=t,env=E,capture_output=True).stdout.split(b'\0'):
                            f and os.path.exists(t.encode()+b'/'+f) and open(t.encode()+b'/'+f,'wb').write(b'solved\n')
                        z=subprocess.run([G,'add','-A'],cwd=t,env=E,capture_output=True)
                    elif x[0]=='EDIT': open(t+'/f1','a').write('more\n'); continue
                    else: z=subprocess.run([exe,*c,*x],cwd=t,env=E,capture_output=True,stdin=subprocess.DEVNULL)
                    q=lambda *a: subprocess.run([G,*a],cwd=t,env=E,capture_output=True).stdout; m=t+'/.git/rebase-apply'
                    # It has words of its own for a file that one side moved and the other took away.
                    said=re.sub(rb'CONFLICT \((rename|modify)/delete\): .*',b'CONFLICT (delete)',z.stdout)
                    all.append((x if x[0]!='am' else x[:4],z.returncode,said,z.stderr,q('log','--format=%H %an <%ae> %ad|%s|%b'),q('status','--porcelain=v2','-z'),q('reflog','--format=%gs'),q('ls-files','-s','-z'),q('diff'),{f:open(m+'/'+f,'rb').read() for f in os.listdir(m) if f!='patch-merge-index'} if os.path.isdir(m) else None))
            R.append(all); shutil.rmtree(t)
        ams+=1
        for x,y in zip(*R):
            if y[1]==97: hand+=1; H[' '.join(x[0])[:60]]=1; break
            if x!=y:
                bad+=1
                if bad<=int(os.environ.get('SHOW',3)):
                    print('DIFF',c,o,'then',x[0],x[1],y[1])
                    for name,a,b in zip(('','status','out','err','commits','files','reflog','index','diff','state'),x,y):
                        if a!=b:
                            if name=='state' and a and b: name,a,b=next((f'state {f}',a.get(f),b.get(f)) for f in sorted({*a,*b}) if a.get(f)!=b.get(f))
                            print('  ',name,'\n     git ',str(a)[:600],'\n     ours',str(b)[:600]); break
                break
        shutil.rmtree(mails)
    shutil.rmtree(d)
print(f'mail: {n} calls of format-patch, {ams} runs of am, {hand} handed over, {bad} differ'); shutil.rmtree(B); os.environ.get('HANDS') and print(*list(H)[:20],sep='\n')
