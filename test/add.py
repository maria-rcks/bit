"""add: ours against real git on random working trees. `speed` times it on 20,000 files."""
import collections, concurrent.futures as cf, os, random, shutil, subprocess, sys, tempfile, time
def modes(O, secs, seed):
    """core.fileMode=false: files that anybody may run or nobody, whatever the index says, and everything that reads or writes it."""
    import random, time
    G=os.environ.get('GIT','/usr/bin/git'); end=time.time()+secs; r=random.Random(seed); n=hand=bad=0
    B=tempfile.mkdtemp(prefix='fm-'); E={'PATH':'/usr/bin:/bin','HOME':B,'GIT_CONFIG_NOSYSTEM':'1','BLOOD_GIT_SLOW':'1','BLOOD_GIT_ORIGINAL':os.path.join(os.path.dirname(os.path.abspath(__file__)),'exit97'),'GIT_EDITOR':'true',**{f'GIT_{w}_{k}':v for w in('AUTHOR','COMMITTER') for k,v in(('NAME','a'),('EMAIL','a@b'),('DATE','1700000000 +0000'))}}
    def run(x,*a,d): return subprocess.run([x,*a],cwd=d,env=E,capture_output=True)
    F=['a','b.sh','d/c','d/e.sh','n1','d/n2']
    def state(d): 
        s={k:run(G,*k.split(),d=d).stdout for k in ('ls-files -s','status --porcelain=v2','rev-parse HEAD HEAD^{tree}','stash list','diff')}
        for f in F:
            p=f'{d}/{f}'; s[f]=open(p,'rb').read() if os.path.isfile(p) else None
        return s
    while time.time()<end:
        m=B+'/m'; shutil.rmtree(m,ignore_errors=True); os.makedirs(m+'/d'); g=lambda *a:run(G,*a,d=m); g('init','-q','-b','main'); val=lambda:''.join(r.choice('xyz')+'\n' for _ in range(r.choice([3,9])))
        for f in F[:4]: open(m+'/'+f,'w').write(val()); f.endswith('.sh') and os.chmod(m+'/'+f,0o755)
        g('add','-A'); g('commit','-qm','one'); g('checkout','-qb','side'); f=r.choice(F[:4]); open(m+'/'+f,'a').write('side\n'); g('update-index','--chmod='+r.choice('+-')+'x',r.choice(F[:4])) if r.random()<.4 else 0; g('commit','-qam','side'); g('checkout','-qf','main'); open(m+'/'+r.choice([f,f,r.choice(F[:4])]),'a').write('main\n'); g('commit','-qam','two')
        g('config','core.fileMode','false')
        for _ in range(r.randrange(1,5)):
            f=r.choice(F); p=m+'/'+f; x=r.random()
            if x<.6 and os.path.exists(p): os.chmod(p,os.stat(p).st_mode^0o111)
            else: open(p,'a').write(r.choice(['new\n','line\n'])); r.random()<.4 and os.chmod(p,0o755)
        open(B+'/p','wb').write(g('diff','main','side').stdout); time.sleep(.01) if r.random()<.5 else 0
        for q in 'go': shutil.rmtree(f'{B}/{q}',ignore_errors=True); shutil.copytree(m,f'{B}/{q}',symlinks=True)
        log=[]
        for _ in range(r.randrange(1,6)):
            f=r.choice(F); a=r.choice([['add','-A'],['add',f],['add','-u'],['add','-N',f],['commit','-am','c'],['commit','-m','c','--',f],['stash'],['stash','pop'],['stash','-u'],['checkout','side'],['checkout','-f','side'],['checkout','--',f],['reset','--hard'],['reset','-q','HEAD~1'],['merge','side'],['merge','--abort'],['merge','side','-Xours'],['rm',f],['rm','--cached',f],['mv',f,'moved'],['update-index','--add',f],['update-index','--chmod=+x',f],['add','--chmod=+x',f],['apply','../p'],['apply','--index','../p'],['apply','--cached','../p'],['apply','-3','../p'],['status'],['status','-s'],['status','--porcelain=v2'],['diff'],['diff','HEAD'],['diff','--raw'],['diff','--cached'],['diff','--stat','HEAD'],['cherry-pick','side'],['rebase','side'],['revert','--no-edit','HEAD'],['restore','--staged',f],['restore','--source=side',f],['switch','main'],['diff-files'],['diff-index','HEAD'],['ls-files','-m'],['clean','-fd'],['update-index','--refresh'],['read-tree','-m','-u','HEAD']]); got=[]; log.append(' '.join(a))
            for q,x in (('g',G),('o',O)): z=run(x,*a,d=f'{B}/{q}'); got.append((z.returncode,z.stdout.replace(b'/g',b'/T'),z.stderr.replace(f'/{q}/'.encode(),b'/T/'),state(f'{B}/{q}')))
            n+=1; X,Y=got
            if Y[0]==97: hand+=1; os.environ.get('HANDS') and print('HAND',a); break
            if (X[0],X[3])!=(Y[0],Y[3]) or X[1:3]!=Y[1:3]:
                bad+=1
                if bad<=int(os.environ.get('SHOW',4)):
                    print('DIFF',log,X[0],Y[0])
                    for w,i in(('out',1),('err',2)):
                        if X[i]!=Y[i]: print('  ',w,X[i][-250:],'|',Y[i][-250:])
                    for k in X[3]:
                        if X[3][k]!=Y[3][k]: print('  ',k,str(X[3][k])[-330:],'\n     |',str(Y[3][k])[-330:])
                break
    shutil.rmtree(B); print(f'fileMode=false: {n} commands, {hand} handed over, {bad} differ')
def filter_server(mode):
    """A filter that stays for all files, as gitattributes(5) describes it. It swaps small and capital letters. MODE: `ok`, or how it fails."""
    i, o = sys.stdin.buffer, sys.stdout.buffer
    def packet():
        h = i.read(4)
        if len(h) < 4: sys.exit(0)
        return None if h == b'0000' else i.read(int(h, 16) - 4)
    def lines():
        out = []
        while (x := packet()) is not None: out.append(x.decode().rstrip('\n'))
        return out
    def say(*a):
        for x in a: o.write(b'0000' if x is None else b'%04x' % (len(x) + 4) + x)
        o.flush()
    lines(); say(b'git-filter-server\n', b'version=2\n', None); lines(); say(b'capability=clean\n', b'capability=smudge\n', *[b'capability=delay\n'] * (mode == 'late'), None); kept = {}
    while True:
        head = dict(x.split('=', 1) for x in lines()); d = b''
        if head['command'] == 'list_available_blobs':
            say(*(b'pathname=' + k.encode() + b'\n' for k in list(kept)[:2]), None, b'status=success\n', None); continue
        while (x := packet()) is not None: d += x
        name = head['pathname']
        if mode == 'late' and head.get('can-delay') == '1': kept[name] = d; say(b'status=delayed\n', None); continue
        if mode == 'late' and name in kept and head['command'] == 'smudge': d = kept.pop(name)
        if mode == 'error' and 'b' in name: say(b'status=error\n', None); continue
        if mode == 'half' and 'b' in name: say(b'status=success\n', None, b'half'); os._exit(1)
        d = d.swapcase(); say(b'status=success\n', None, *(d[k:k + 60000] for k in range(0, len(d), 60000)), None, None)
def line_ends(O, secs, seed):
    """Line ends that attributes files and settings convert, both ways, in files with LF, CRLF, some of each and odd bytes, and all commands that
    look at files. Git's warnings are counted apart. A few of a thousand differ: git takes a file for changed when only its size was another one,
    and has one line more when `core.safecrlf=true` stops a stash."""
    import random, time
    G=os.environ.get('GIT','/usr/bin/git'); end=time.time()+secs; r=random.Random(seed); n=hand=bad=words=0
    B=tempfile.mkdtemp(prefix='fm-'); E={'PATH':'/usr/bin:/bin','HOME':B,'GIT_CONFIG_NOSYSTEM':'1','BLOOD_GIT_SLOW':'1','BLOOD_GIT_ORIGINAL':os.path.join(os.path.dirname(os.path.abspath(__file__)),'exit97'),'GIT_EDITOR':'true',**{f'GIT_{w}_{k}':v for w in('AUTHOR','COMMITTER') for k,v in(('NAME','a'),('EMAIL','a@b'),('DATE','1700000000 +0000'))}}
    def run(x,*a,d): return subprocess.run([x,*a],cwd=d,env=E,capture_output=True)
    F=['a','b.bat','d/c','d/e.bat','n1','d/n2.bat']
    ATT=['* text=auto\n','* text=auto\n*.bat text eol=crlf\n','*.bat text\n','* text=auto eol=lf\n','* text=auto eol=crlf\n','*.bat eol=crlf\n','* -text\n','a text\nd/* eol=lf\n','* text=auto\nb.bat -text\n','*.bat binary\n','* text\n','* crlf\n*.bat -crlf\n','* crlf=input\n','[attr]dos text eol=crlf\n*.bat dos\n','"b.bat" text\r\n*.q text=auto\r\n','* text=input\n']
    here=os.path.abspath(__file__); filters=os.environ.get('FILTERS')
    if filters: ATT=['* filter=f\n','*.bat filter=f\n','* filter=f text=auto eol=crlf\n','* ident\n','* ident filter=f\n','*.bat ident text eol=crlf\n','d/* filter=f\na ident\n','* text=auto\n','* filter=f -text\n']
    def state(d): 
        s={k:run(G,*k.split(),d=d).stdout for k in ('ls-files -s','status --porcelain=v2','rev-parse HEAD HEAD^{tree}','stash list','diff')}; s['att']=open(d+'/.gitattributes','rb').read() if os.path.exists(d+'/.gitattributes') else None
        for f in F:
            p=f'{d}/{f}'; s[f]=open(p,'rb').read() if os.path.isfile(p) else None
        return s
    while time.time()<end:
        m=B+'/m'; shutil.rmtree(m,ignore_errors=True); os.makedirs(m+'/d'); g=lambda *a:run(G,*a,d=m); g('init','-q','-b','main'); end_=lambda:r.choice(['\n','\r\n','\r\n']); 
        def val(): e=end_(); return ''.join(r.choice('xyz')+(e if r.random()<.93 else end_()) for _ in range(r.choice([3,9])))+r.choice(['']*9+['\0b','a\rb\n'])
        w=lambda f,s,mode='w': open(m+'/'+f,mode,newline='').write(s)
        if filters:
            plain=val; val=lambda:plain()+r.choice(['','$Id$'+end_(),'x $Id: old $ y'+end_(),'$Id'])
            stays=('filter.f.process',f"python3 {here} --filter {r.choice(['ok','ok','ok','late','late','error','half'])}")
            for k,v in r.choice([[stays],[stays],[('filter.f.clean','tr a-zA-Z A-Za-z'),('filter.f.smudge','tr a-zA-Z A-Za-z')],[('filter.f.clean','tr a-z A-Z')],[('filter.f.clean','sh -c "cat; echo %f"'),('filter.f.smudge','sed \\$d')],[('filter.f.clean','head -c 2; exit 3')],[('filter.f.smudge','nothing-there')]]): g('config',k,v)
        early=r.random()<.5; conf=r.choice([[],[],['core.autocrlf','true'],['core.autocrlf','input'],['core.autocrlf','input'],['core.eol','crlf']]); a0=r.choice(ATT)
        if early: conf and g('config',*conf); r.random()<.6 and w('.gitattributes',a0)
        for f in F[:4]: w(f,val())
        g('add','-A'); g('add','--renormalize','.'); g('commit','-qm','one'); g('checkout','-qb','side'); f=r.choice(F[:4]); w(f,'side'+end_(),'a'); r.random()<.2 and w('.gitattributes',r.choice(ATT)); g('add','-A'); g('add','--renormalize','.'); g('commit','-qam','side'); g('checkout','-qf','main'); w(r.choice([f,f,r.choice(F[:4])]),'main'+end_(),'a'); g('commit','-qam','two')
        if not early: conf and g('config',*conf); r.random()<.6 and w('.gitattributes',a0); r.random()<.5 and (g('add','.gitattributes'),g('add','--renormalize','.'),g('commit','-qm','att'))
        if r.random()<.15: g('config','core.safecrlf',r.choice(['true','false','warn']))
        for _ in range(r.randrange(1,5)):
            f=r.choice(F); p=m+'/'+f; x=r.random()
            if x<.25: w(f,val())
            elif x<.35 and os.path.exists(p): d_=open(p,'rb').read(); open(p,'wb').write(d_.replace(b'\r\n',b'\n') if r.random()<.5 else d_.replace(b'\n',b'\r\n'))
            elif x<.45: w('.gitattributes',r.choice([z for z in ATT if 'auto' in z or '-text' in z or 'binary' in z]))
            else: w(f,r.choice(['new','line'])+end_(),'a')
        open(B+'/p','wb').write(g('diff','main','side').stdout); time.sleep(.01) if r.random()<.5 else 0
        for q in 'go': shutil.rmtree(f'{B}/{q}',ignore_errors=True); shutil.copytree(m,f'{B}/{q}',symlinks=True)
        log=[]
        for _ in range(r.randrange(1,6)):
            f=r.choice(F); a=r.choice([['add','-A'],['add','--renormalize','.'],['add','--renormalize','-v',f],['add','--renormalize','-n','.'],['ls-files','--eol'],['ls-files','--eol','-o','--exclude-standard'],['add',f],['add','-u'],['add','-N',f],['commit','-am','c'],['commit','-m','c','--',f],['stash'],['stash','pop'],['stash','-u'],['checkout','side'],['checkout','-f','side'],['checkout','--',f],['reset','--hard'],['reset','-q','HEAD~1'],['merge','side'],['merge','--abort'],['merge','side','-Xours'],['rm',f],['rm','--cached',f],['mv',f,'moved'],['update-index','--add',f],['update-index','--chmod=+x',f],['add','--chmod=+x',f],['apply','../p'],['apply','--index','../p'],['apply','--cached','../p'],['apply','-3','../p'],['status'],['status','-s'],['status','--porcelain=v2'],['diff'],['diff','HEAD'],['diff','--raw'],['diff','--cached'],['diff','--stat','HEAD'],['cherry-pick','side'],['rebase','side'],['revert','--no-edit','HEAD'],['restore','--staged',f],['restore','--source=side',f],['switch','main'],['diff-files'],['diff-index','HEAD'],['ls-files','-m'],['clean','-fd'],['update-index','--refresh'],['archive','HEAD'],['hash-object',f],['hash-object','-w','--path=a',f],['blame','-s',f],['stash','--','d'],['stash','-k'],['stash','push','-S'],['commit','-m','c'],['diff',f],['diff','HEAD~1'],['diff','--name-only'],['checkout','HEAD~1'],['checkout','HEAD~1','--',f],['reset','--merge'],['add','-v',f],['diff','--check'],['grep','-c','x']]); got=[]; log.append(' '.join(a)); os.environ.get('KEEP') and (shutil.rmtree(B+'/was',ignore_errors=True), subprocess.run(['cp','-a',B+'/o',B+'/was']))
            for q,x in (('g',G),('o',O)): z=run(x,*a,d=f'{B}/{q}'); got.append((z.returncode,z.stdout.replace(b'/g',b'/T'),z.stderr.replace(f'/{q}/'.encode(),b'/T/'),state(f'{B}/{q}')))
            n+=1; X,Y=got
            if Y[0]==97: hand+=1; os.environ.get('HANDS') and print('HAND',a); break
            if (X[0],X[1],X[3])==(Y[0],Y[1],Y[3]) and X[2]!=Y[2]: words+=1; os.environ.get('WORDS_') and words<=int(os.environ['WORDS_']) and print('WORDS',log,X[2].decode()[-400:],'|',Y[2].decode()[-400:]); continue
            if (X[0],X[3])!=(Y[0],Y[3]) or X[1:3]!=Y[1:3]:
                bad+=1
                if bad<=int(os.environ.get('SHOW',4)):
                    print('DIFF',log,X[0],Y[0])
                    if os.environ.get('KEEP'): subprocess.run(['cp','-a',B+'/was',os.environ['KEEP']+f'/{bad}'])
                    for w,i in(('out',1),('err',2)):
                        if X[i]!=Y[i]: print('  ',w,X[i][-250:],'|',Y[i][-250:])
                    for k in X[3]:
                        if X[3][k]!=Y[3][k]: print('  ',k,str(X[3][k])[-330:],'\n     |',str(Y[3][k])[-330:])
                break
    shutil.rmtree(B); print(f'line ends: {n} commands, {hand} handed over, {bad} differ, {words} in warnings only')
if sys.argv[1] == '--filter': filter_server(sys.argv[2])
if os.environ.get('ENDS'): line_ends(os.path.abspath(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3])); sys.exit()
if os.environ.get('MODES'): modes(os.path.abspath(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3])); sys.exit()
home = os.path.expanduser('~'); R = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/dist/git')
d = tempfile.mkdtemp(prefix='add-', dir='/dev/shm'); hand = d + '/handoff'; open(hand, 'w').close()
base = {'PATH': os.environ['PATH'], 'HOME': d, 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_ORIGINAL': os.path.dirname(os.path.abspath(__file__)) + '/original.sh', 'HANDOFF': hand,
        **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'), ('DATE', '1700000000 +0000'))}}
# FRONT=1 runs every command as a program does: from elsewhere, with `-C` and settings in front.
FRONT = ['-c', 'core.fsync=objects,reference', '-c', 'core.fsyncMethod=fsync', '-c', 'core.fsmonitor=false', '-c', 'sparse.expectFilesOutsideOfPatterns=false'] if os.environ.get('FRONT') else []
def git(*a, cwd, exe=R, env={}): r = subprocess.run([exe, *(["-C", cwd, *FRONT] if FRONT else []), *a], cwd="/" if FRONT else cwd, env={**base, **env}, capture_output=True); return r.returncode, r.stdout, r.stderr
def put(p, data): os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(data)
if sys.argv[1:] == ['speed']:
    g = d + '/g'; os.mkdir(g); git('init', '-q', cwd=g); rnd = random.Random(1)
    for i in range(200):
        for j in range(100): put(f'{g}/d{i}/some-file-name-{j}.ts', b''.join(b'const x%d = "%d"\n' % (k, rnd.random() * 1e9) for k in range(rnd.randint(20, 200))))
    empty = d + '/empty'; shutil.copytree(g + '/.git', empty)
    def time(label, prep, *a):
        for exe in (R, O):
            r = subprocess.run(['hyperfine', '-N', '-w', '1', '-r', '12', '-p', prep, f'{exe} add ' + ' '.join(a)], cwd=g, env=base, capture_output=True, text=True); print(f'{label:28}', os.path.basename(exe), next((l.strip() for l in r.stdout.splitlines() if 'Time' in l), r.stderr[-200:]))
    open(d + '/reset.sh', 'w').write(f'rm -rf {g}/.git; cp -a {empty} {g}/.git\n'); time('everything, new repository', f'sh {d}/reset.sh', '-A')
    git('add', '-A', cwd=g); git('commit', '-qm', 'x', cwd=g); git('status', cwd=g); idx = d + '/idx'; shutil.copy(g + '/.git/index', idx)
    time('nothing changed', 'true', '-A'); put(g + '/d5/some-file-name-5.ts', b'changed\n'); put(g + '/d6/new.ts', b'new\n')
    time('two files changed, -A', f'cp {idx} {g}/.git/index', '-A'); time('one file by name', f'cp {idx} {g}/.git/index', 'd5/some-file-name-5.ts'); shutil.rmtree(d); sys.exit()
NEST = d + '/nest'; os.mkdir(NEST); git('init', '-q', cwd=NEST); put(NEST + '/in', b'1'); git('add', 'in', cwd=NEST); git('commit', '-qm', 'n', cwd=NEST)
HOOK = '#!/bin/sh\necho "$@" >>.git/hooked\n'
NAMES = ['a', 'b', 'c.txt', 'c-d', 'c', 'x.o', 'keep.o', 'é', 'sp ace', 'b.log', 'z0', '.hid']
def path(r, deep=3): return '/'.join(r.choice(['git~1', '.git.', '.GIT ']) if r.random() < .004 else r.choice(NAMES) for _ in range(r.randint(1, deep)))
def linked(p, g):
    while len(p) > len(g):
        if os.path.islink(p): return True
        p = os.path.dirname(p)
    return False
def scramble(r, g, times):
    for _ in range(times):
        p = os.path.join(g, path(r)); par = os.path.dirname(p); act, data = r.random(), r.choice([b'', b'x\n', b'crlf\r\n', b'bin\0\r', r.randbytes(r.randint(0, 4000)), b'same\n'])
        # Never write through a link: it could lead out of this folder.
        if linked(par, g) or os.path.islink(p) and not .55 <= act < .7: continue
        try:
            if act < .55: put(p, data)
            elif act < .7 and os.path.lexists(p): shutil.rmtree(p) if os.path.isdir(p) and not os.path.islink(p) else os.unlink(p)
            elif act < .78 and os.path.isfile(p): os.chmod(p, os.stat(p).st_mode ^ 0o111)
            elif act < .86: os.makedirs(par, exist_ok=True); os.symlink(r.choice(['a', 'nowhere', '/x', '../b']), p)
            elif act < .92: put(os.path.join(par, '.gitignore'), r.choice([b'*.o\n!keep.o\n', b'b/\n', b'/c\n*.log\n', b'z?\n', b'c**/*\n', b'a**/b\n!.**/a\n', b'b\0\nz0\n', b'*?*?*?*?*?*?*?*?*?b\n']))
            elif act < .922 and os.path.isdir(par): os.symlink('.gitattributes', os.path.join(par, '.gitattributes'))
            elif act < .926 and os.path.isdir(par): put(os.path.join(par, 'rules'), b'*.o\nb\n'); os.symlink(r.choice(['rules', 'rules', 'nowhere', '.gitignore']), os.path.join(par, '.gitignore'))
            elif act < .94: put(os.path.join(par, '.gitattributes'), r.choice([b'* text=auto\n', b'* text=auto eol=lf\n', b'* -text\n', b'*.txt -diff -merge\n', b'* binary\n', b'b diff=foo\nc* whitespace=trailing-space\n', b'*.o filter=up\n', b'/a/** linguist-generated=true\n*.{bat,txt} text eol=crlf\n', b'c.txt export-subst\n', b'* text\nb -text\n', b'* text=auto\n*.txt text\n', b'* text=auto\nb eol=lf\n', b'*.txt eol=lf\n', b'*.txt text eol=crlf\n', b'a eol=crlf\n', b'*.o binary\n']))
            elif act < .955 and not os.path.lexists(p): shutil.copytree(NEST, p)
            elif act < .96 and not os.path.lexists(p): put(p + '/.git/HEAD', b'not a repository\n')
            elif os.path.isfile(p): os.utime(p)
        except OSError: pass
def entries(g):
    """Every entry as a list. Change time, device and inode differ between two copies, so they are
    replaced by whether they equal the file's own."""
    p = g + '/.git/index'; out = []
    if not os.path.exists(p): return out
    b = open(p, 'rb').read(); at = 12
    for _ in range(int.from_bytes(b[8:12], 'big')):
        w = [int.from_bytes(b[at + 4 * i:at + 4 * i + 4], 'big') for i in range(10)]; x = 2 if b[at + 60] & 0x40 else 0; end = b.index(b'\0', at + 62 + x); name = b[at + 62 + x:end]
        try: st = os.lstat(os.path.join(g.encode(), name)); own = [w[0] == int(st.st_ctime_ns // 10**9), w[1] == st.st_ctime_ns % 10**9, w[4] == st.st_dev & 0xFFFFFFFF, w[5] == st.st_ino & 0xFFFFFFFF]
        except OSError: own = ['no file', w[0] == 0]
        out.append((name, own, w[2:4], w[6:], b[at + 40:at + 60].hex(), b[at + 60:at + 62 + x].hex())); at += (end - at + 8) // 8 * 8
    return out
def shape(g):
    objs = sorted(os.path.join(p, f)[len(g):] for p, _, fs in os.walk(g + '/.git/objects') for f in fs); return entries(g), objs, git('write-tree', '--missing-ok', cwd=g), git('status', '--porcelain', cwd=g), [l for l in git('fsck', '--strict', cwd=g)[1].splitlines() if not l.startswith((b'dangling', b'notice'))], sorted(f for f in os.listdir(g + '/.git') if 'lock' in f), open(g + '/.git/hooked').read().splitlines() if os.path.exists(g + '/.git/hooked') else []
def tree_ext(g): b = open(g + '/.git/index', 'rb').read() if os.path.exists(g + '/.git/index') else b''; i = b.rfind(b'TREE'); return b[i:-20] if i > 0 else b''
CALM = False
def calm():
    """Facts about files count in whole seconds. In a repeat, both copies are made early in the same one."""
    if CALM and time.time() % 1 > .35: time.sleep(1.02 - time.time() % 1)
def again(seed):
    global CALM
    CALM = True
    try: return case(seed)
    finally: CALM = False
EVERYWHERE = [b'* text=auto\n', b'* text\n', b'* eol=lf\n', b'*.txt text eol=crlf\n', b'\xef\xbb\xbf[attr]mine text\n* mine\n', b'a b@d text\n', b'* -text\n']
def rare(seed, git, names, **more):
    """Now and then a sparse checkout: files left out by patterns or by folders. SPARSE=1 makes it every time."""
    r = random.Random(f'sparse {seed}'); tops = sorted({n.split('/')[0] for n in names if '/' in n})
    if r.random() > float(os.environ.get('SPARSE', .08)): return
    if tops and r.random() < .3: git('sparse-checkout', 'set', '--cone', '--skip-checks', *r.sample(tops, r.randrange(min(3, len(tops) + 1))), **more)
    else: git('sparse-checkout', 'set', '--no-cone', *r.choice([[], ['/*']]), *['/' + n for n in r.sample([n for n in names if '\n' not in n], r.randrange(5))], *r.choice([[], [], ['!/' + r.choice([n for n in names if '\n' not in n])], ['.git*']]), **more)
def case(seed):
    r = random.Random(seed); w = f'{d}/{seed}'; m, g, o = w + '/m', w + '/g', w + '/o'; os.makedirs(m); e = {}
    # The user's own attributes, from each place they can come from.
    if seed % 6 == 0: put(w + '/home/' + (x := r.choice(['.config', '.config', 'other'])) + '/git/attributes', r.choice(EVERYWHERE)); e = {'HOME': w + '/home', **({'XDG_CONFIG_HOME': w + '/home/other'} if x == 'other' else {}), **r.choice([{}, {}, {'GIT_ATTR_NOSYSTEM': '1'}, {'GIT_ATTR_SOURCE': 'HEAD'}])}
    git('init', '-q', cwd=m); scramble(r, m, r.randint(0, 25))
    if r.random() < .8: git('add', '-A', cwd=m); git('commit', '-qm', 'x', '--allow-empty', cwd=m)
    if r.random() < .3: git('gc', '-q', cwd=m)
    rare(seed, git, NAMES + ['a/b', 'c/a'], cwd=m)
    # Among more than 32 packs objects are looked up in another way.
    if r.random() < .06: [subprocess.run([R, 'pack-objects', '-q', '.git/objects/pack/pack'], cwd=m, env=base, input=(lambda l: l[k % len(l)][:40])(git('rev-list', '--objects', '--all', cwd=m)[1].split(b'\n')) + b'\n' + subprocess.run([R, 'hash-object', '-w', '--stdin'], cwd=m, env=base, input=b'litter %d' % k, capture_output=True).stdout, capture_output=True) for k in range(36)]
    # Rules that come later than the files they name, so ignored folders have tracked files.
    if r.random() < .25: open(m + '/.git/info/exclude', 'w').write(r.choice(['a/\n', 'b\n', 'c/\n', 'a/*\n', 'z0/\n!z0/b\n', '*.o\n', 'b/c\n']))
    if r.random() < .15: git('config', *r.choice([('core.trustctime', 'false'), ('core.checkStat', 'minimal'), ('core.checkStat', 'default'), ('core.checkStat', 'Minimal')]), cwd=m)
    if r.random() < .05: put(m + '/.git/hooks/post-index-change', HOOK.encode()); os.chmod(m + '/.git/hooks/post-index-change', 0o755)
    out = []
    for step in range(3):
        scramble(r, m, r.randint(0, 9)); fresh = r.random() < .5
        # Two copies of one original. Their inodes and change times are new: in half the rounds git
        # records those first, so that most files count as unchanged.
        calm()
        for x in (g, o): shutil.rmtree(x, ignore_errors=True); shutil.copytree(m, x, symlinks=True)
        if fresh: [git('update-index', '--refresh', '-q', cwd=x) for x in (g, o)]
        a = r.choice([['-A'], ['-A'], ['.'], ['-u'], ['-A', '.'], [path(r)], [path(r), path(r)], ['--', path(r)], ['-A', '--', path(r, 1)], ['-u', path(r, 1)], [path(r, 1) + '/'], ['./' + path(r)], ['*.txt'], [], ['.git/config'], ['.git'], ['.git/'], ['a/../.git/HEAD'], ['x/.git/HEAD'], ['git~1'], ['.git.'], ['.git '], ['.GIT/x']])
        # Often a file git knows, by its exact name: random paths seldom hit one.
        known = [f for f in git('ls-files', '-z', cwd=m)[1].decode(errors='surrogateescape').split('\0') if f]
        if known and r.random() < .2: a = r.choice([[], ['--'], ['-A', '--'], ['-u']]) + [r.choice(known) for _ in range(r.choice([1, 1, 2]))]
        # Options beside those, patterns, and other folders to start from.
        if a and r.random() < .35: a = r.sample(['-f', '-n', '-v', '-N', '--chmod=+x', '--chmod=-x', '--ignore-removal', '-nv', '-fv', '--ignore-errors'], r.choice([1, 1, 2])) + a
        if a and r.random() < .15: a = a + r.choice([[':!' + path(r)], ['*' + path(r, 1)], [path(r, 1) + '/*'], ['nope'], [':/'], [':/' + path(r)], ['b/../' + path(r)]])
        sub = r.choice([os.path.relpath(q, m) for q, _, _ in os.walk(m) if '/.git' not in q]) if r.random() < .25 else '.'
        # An ignore file only the index has still counts when it was left out of the working tree.
        if seed % 9 == 0 and step == 1: [git('add', '-f', '.gitignore', cwd=x) and git('update-index', '--skip-worktree', '.gitignore', cwd=x)[0] == 0 and os.path.lexists(x + '/.gitignore') and os.unlink(x + '/.gitignore') for x in (g, o)]
        x, y = [(c, p, q.replace(z.encode(), b'TOP')) for z, (c, p, q) in ((g, git('add', *a, cwd=f'{g}/{sub}', env=e)), (o, git('add', *a, cwd=f'{o}/{sub}', exe=O, env=e)))]; t0 = tree_ext(g), tree_ext(o); s, t = shape(g), shape(o)
        if x != y or s != t or t0[0] != t0[1]: out.append(f'DIFF seed {seed} step {step} in {sub} add {a}: {x} {y} ' + ' | '.join(str([q for q in p if q not in v][:3] if isinstance(p, list) else (p if p != v else '')) + ' / ' + str([q for q in v if q not in p][:3] if isinstance(v, list) else (v if p != v else '')) for p, v in zip(s, t) if p != v) + (' cached tree' if t0[0] != t0[1] else ''))
        [os.path.exists(x + '/.git/hooked') and os.unlink(x + '/.git/hooked') for x in (g, o)]
        if y == x and os.environ.get('WHY'):
            files = [os.path.join(p, f) for p, _, fs in os.walk(m) if '/.git' not in p for f in fs]; cr = any(b'\r' in open(f, 'rb').read() for f in files if not os.path.islink(f)); at = any(f.endswith('.gitattributes') for f in files)
            h = git('add', *a, cwd=m, exe=O, env={'BLOOD_GIT_ORIGINAL': '/bin/false'})[0] != 0; out.append('WHY ' + ('handed' if h else 'ours') + ' ' + ('error' if x[0] else 'ok') + (' cr' if cr else '') + (' attributes' if at else '') + ' ' + ('-u' if '-u' in a else 'all' if not a or a[-1] in ('-A', '.') else 'path'))
        shutil.rmtree(m); os.rename(g, m)
    shutil.rmtree(w); return out
n = int(sys.argv[1]) if sys.argv[1:] else 400
with cf.ProcessPoolExecutor(16) as pool: bad = [b for out in pool.map(case, range(n)) for b in out]
why = collections.Counter(b for b in bad if b.startswith('WHY')); bad = [b for b in bad if not b.startswith('WHY')]
for k, v in sorted(why.items(), key=lambda x: -x[1]): print(v, k)
# Facts count in whole seconds, so two runs on either side of a tick can differ. Such a case doesn't
# differ again; one that does twice more is real.
seeds = sorted({int(b.split()[2]) for b in bad}); ticks = [x for x in seeds if not case(x) or not again(x)]
bad = [b for b in bad if int(b.split()[2]) not in ticks]
print('\n'.join(b[:700] for b in bad[:8])); print(f'same: {n * 3} adds, {len(bad)} differences; {len(ticks)} seeds differed once across a clock tick; {len(open(hand, "rb").read().splitlines())} handed to the original'); shutil.rmtree(d)
