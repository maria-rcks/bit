"""Every setting that git knows, one at a time, against the commands of every day: none may make a command hand over that it doesn't
concern, and with each of them the output has to be git's. Args: BIN [read|write] [PART/PARTS]. Lists what is handed over, by setting."""
import os, re, shutil, subprocess, sys, tempfile, concurrent.futures as cf
here = os.path.dirname(os.path.abspath(__file__)); O = os.path.abspath(sys.argv[1]); kind = sys.argv[2] if len(sys.argv) > 2 else 'read'; part, parts = map(int, (sys.argv[3] if len(sys.argv) > 3 else '1/1').split('/')); G = os.environ.get('GIT', '/usr/bin/git')
B = tempfile.mkdtemp(prefix='set-', dir='/dev/shm' if os.path.isdir('/dev/shm') else None); NOW = '1700000000 +0000'
E = {'PATH': '/usr/bin:/bin', 'HOME': B, 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_SLOW': '1', 'BLOOD_GIT_ORIGINAL': here + '/exit97', 'LANG': 'C.UTF-8', 'GIT_EDITOR': 'true', 'GIT_AUTHOR_DATE': NOW, 'GIT_COMMITTER_DATE': NOW, **{f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'a'), ('EMAIL', 'a@b'))}}
def sh(exe, *a, cwd): return subprocess.run([exe, *a], cwd=cwd, env=E, capture_output=True, stdin=subprocess.DEVNULL, timeout=60)
d = B + '/base'; os.makedirs(d + '/s'); g = lambda *a: sh(G, *a, cwd=d); g('init', '-q', '-b', 'main')
for i in range(5): open(d + '/f', 'a').write(f'{i}\n' * 4); open(d + f'/s/g{i}', 'w').write('x\n'); g('add', '.'); g('commit', '-qm', f'c{i}')
g('tag', 'v1'); g('checkout', '-q', '-b', 'b', 'HEAD~1'); open(d + '/z', 'w').write('z\n'); g('add', '.'); g('commit', '-qm', 'z'); g('checkout', '-q', 'main'); g('mv', 's/g0', 's/g9'); g('commit', '-qm', 'moved')
if kind == 'read': g('mv', 's/g1', 's/g8'); open(d + '/f', 'a').write('w\n'); open(d + '/new', 'w').write('n\n')
READ = ['status', 'status --short', 'log -2', 'log --oneline -3', 'log -p -2', 'log --stat -2', 'show', 'show HEAD:f', 'diff', 'diff --stat', 'diff HEAD~1 --name-status', 'diff-tree -p HEAD', 'rev-parse HEAD', 'rev-parse --short HEAD', 'rev-parse --abbrev-ref HEAD', 'rev-list --count HEAD', 'ls-files', 'ls-files -o --exclude-standard', 'ls-tree HEAD', 'cat-file -p HEAD', 'branch', 'branch -vv', 'tag', 'for-each-ref', 'show-ref', 'merge-base HEAD b', 'blame f', 'grep x', 'describe --tags', 'shortlog -s HEAD', 'diff-index HEAD', 'diff-files', 'name-rev HEAD', 'symbolic-ref HEAD', 'count-objects', 'check-ignore f', 'reflog -2', 'stash list', 'config user.name', 'remote -v', 'fsck', 'format-patch -1 --stdout', 'worktree list']
WRITE = ['add f', 'commit -qm x', 'commit --allow-empty -m x', 'checkout b', 'switch -c n', 'checkout -- f', 'restore f', 'reset --hard HEAD~1', 'merge b --no-edit', 'rebase b', 'cherry-pick b', 'revert --no-edit HEAD~2', 'stash', 'tag t2', 'tag -am m t3', 'branch n', 'branch -d b', 'fetch . main', 'pull --no-rebase --no-edit . b', 'rm -q f', 'mv f f2', 'clean -fd', 'gc -q', 'config a.b c', 'worktree add ../wt', 'init q', 'clone -q . q']
VALUES = {'uploadpack.packobjectshook': ['/nonexistent'], 'pull.twohead': ['ort'], 'column.clean': ['auto'], 'checkout.workers': ['4'], 'checkout.thresholdforparallelism': ['4'], 'protocol.allow': ['always'], 'commitgraph.changedpathsversion': ['2'], 'core.repositoryformatversion': ['0'], 'core.bare': ['false'], 'core.worktree': [], 'core.gitproxy': ['x'], 'core.eol': ['lf'], 'core.autocrlf': ['false'], 'core.abbrev': ['9', 'auto'], 'core.compression': ['5'], 'core.loosecompression': ['5'], 'core.pager': ['cat'], 'core.editor': ['true'], 'core.checkstat': ['default'], 'core.whitespace': ['trailing-space'], 'core.fsmonitor': ['false'], 'core.sharedrepository': ['umask'], 'core.excludesfile': ['/nonexistent'], 'core.attributesfile': ['/nonexistent'], 'core.hookspath': ['.git/hooks'], 'core.sshcommand': ['ssh'], 'core.commentchar': [';'], 'core.commentstring': [';'], 'core.askpass': ['true'], 'core.ignorecase': ['false'], 'core.bigfilethreshold': ['512m'], 'core.packedgitlimit': ['256m'], 'core.packedgitwindowsize': ['1m'], 'core.deltabasecachelimit': ['96m'], 'core.notesref': ['refs/notes/commits'], 'core.createobject': ['link'], 'core.fsync': ['none'], 'core.fsyncmethod': ['fsync'], 'core.whitespace ': [], 'core.splitindex': ['false'], 'core.untrackedcache': ['keep'], 'core.ignorestat': ['false'],
    'diff.algorithm': ['myers', 'histogram'], 'diff.colormoved': ['zebra'], 'diff.submodule': ['log'], 'diff.ignoresubmodules': ['none'], 'diff.wserrorhighlight': ['all'], 'diff.context': ['1'], 'diff.interhunkcontext': ['1'], 'diff.renamelimit': ['100'], 'diff.renames': ['true', 'false', 'copies'], 'diff.external': [], 'diff.orderfile': [], 'diff.tool': ['vimdiff'], 'diff.statgraphwidth': ['20'], 'diff.statnamewidth': ['20'], 'diff.srcprefix': ['x/'], 'diff.dstprefix': ['y/'], 'diff.wordregex': ['[a-z]+'], 'diff.dirstat': ['lines'], 'diff.colormovedws': ['no'],
    'log.date': ['iso', 'short'], 'log.diffmerges': ['on'], 'log.graphcolors': ['red'], 'log.decorate': ['short', 'no'], 'log.follow': ['false', 'true'], 'log.showsignature': ['false'], 'format.pretty': ['oneline', 'fuller', '%h %s'], 'format.suffix': ['.txt'], 'format.numbered': ['auto'], 'format.thread': ['shallow'], 'format.from': ['true'], 'format.signature': ['x'], 'format.coverletter': ['auto'], 'format.notes': ['false'], 'format.usethread': [], 'format.useautobase': ['false'], 'format.filenamemaxlength': ['40'], 'format.attach': [], 'format.signaturefile': [], 'format.outputdirectory': ['q'],
    'push.default': ['simple', 'current'], 'pull.ff': ['true', 'only'], 'pull.rebase': ['false', 'true'], 'merge.conflictstyle': ['zdiff3'], 'merge.ff': ['true'], 'merge.renamelimit': ['100'], 'merge.tool': ['vimdiff'], 'merge.directoryrenames': ['conflict'], 'merge.verbosity': ['2'], 'merge.log': ['false'], 'merge.verifysignatures': ['false'], 'status.showuntrackedfiles': ['normal', 'no'], 'status.renames': ['true'], 'status.renamelimit': ['100'], 'status.submodulesummary': ['false'], 'branch.sort': ['refname', '-committerdate'], 'tag.sort': ['version:refname'], 'init.defaultbranch': ['main'], 'init.defaultobjectformat': ['sha1'], 'init.defaultrefformat': ['files'], 'credential.helper': ['store'], 'fetch.parallel': ['4'], 'fetch.recursesubmodules': ['on-demand'], 'fetch.output': ['full'], 'fetch.negotiationalgorithm': ['default'], 'gc.auto': ['0', '6700'], 'gc.pruneexpire': ['2.weeks.ago'], 'gc.reflogexpire': ['90.days'], 'gc.reflogexpireunreachable': ['30.days'], 'gc.worktreepruneexpire': ['3.months.ago'], 'gc.logexpiry': ['1.day'], 'index.version': ['2'], 'index.threads': ['true'], 'help.autocorrect': ['prompt'], 'column.ui': ['never', 'auto'], 'column.branch': ['never'], 'column.tag': ['never'], 'column.status': ['never'], 'rebase.backend': ['merge'], 'rebase.missingcommitscheck': ['warn'], 'rebase.instructionformat': ['%s'], 'gpg.format': ['ssh'], 'gpg.mintrustlevel': ['fully'], 'include.path': ['/nonexistent'], 'blame.date': ['short'], 'blame.coloring': ['none'], 'i18n.commitencoding': ['utf-8'], 'i18n.logoutputencoding': ['utf-8'], 'protocol.version': ['2'], 'safe.directory': ['*'], 'user.name': ['x y'], 'user.email': ['x@y'], 'user.useconfigonly': ['true'], 'commit.cleanup': ['default'], 'commit.template': [], 'commit.gpgsign': ['false'], 'tag.gpgsign': ['false'], 'push.gpgsign': ['false'], 'push.recursesubmodules': ['check'], 'submodule.recurse': ['false', 'true'], 'extensions.objectformat': [], 'extensions.refstorage': [], 'extensions.compatobjectformat': [], 'extensions.partialclone': [], 'extensions.worktreeconfig': ['false'], 'core.sparsecheckout': ['false'], 'core.filemode': ['true'], 'core.symlinks': ['true'], 'grep.patterntype': ['basic', 'extended'], 'grep.threads': ['2'], 'versionsort.suffix': ['-rc'], 'mailmap.file': ['/nonexistent'], 'mailmap.blob': [], 'notes.displayref': [], 'notes.rewritemode': ['concatenate'], 'notes.mergestrategy': ['manual'], 'interactive.difffilter': ['cat'], 'log.excludedecoration': ['refs/x/*'], 'log.initialdecorationset': ['all'], 'checkout.defaultremote': ['origin'], 'clone.defaultremotename': ['origin'], 'clone.filtersubmodules': ['false'], 'transfer.credentialsinurl': ['allow'], 'rerere.enabled': ['false'], 'attr.tree': [], 'trace2.eventtarget': ['0'], 'trace2.normaltarget': ['0'], 'trace2.perftarget': ['0'], 'commitgraph.generationversion': ['2'], 'feature.experimental': ['false'], 'feature.manyfiles': ['false']}
def values(n):
    n = n.lower()
    if n in VALUES: return VALUES[n]
    if n == 'color.pager': return ['true']
    # What stops git itself says nothing.
    if n in ('core.fsyncobjectfiles',): return []
    if n == 'branch.autosetuprebase': return ['always']
    if n == 'pack.indexversion': return ['2']
    if n == 'includeif.<condition>.path': return ['/nonexistent']
    if n.startswith('color.'): return ['auto'] if n.count('.') == 1 else ['blue']
    if n.startswith('fsck.') or '.fsck.' in n: return ['warn'] if not n.endswith('skiplist') else []
    if re.search(r'(window|depth|limit|threads|size|threshold|timeout|hours|compression|version|memory|parallel|jobs)$', n): return ['4']
    return ['true']
names = [n for n in sh(G, 'help', '--config', cwd=d).stdout.decode().split() if re.fullmatch(r'[A-Za-z0-9.<>*_-]+', n)]
keys = [(re.sub(r'<[^>]*>|\*', 'x', n), v) for n in names for v in values(n)][part - 1::parts]
def go(exe, c, extra, tag):
    if kind == 'read': t = f'{B}/{tag}'
    else: t = tempfile.mkdtemp(dir=B) + '/r'; shutil.copytree(d, t, symlinks=True)
    sh(G, 'update-index', '-q', '--refresh', cwd=t) if kind == 'write' else None
    if c in ('add f', 'commit -qm x', 'checkout -- f', 'restore f', 'stash'): open(t + '/f', 'a').write('w\n')
    if c == 'commit -qm x': sh(G, 'add', '-A', cwd=t)
    z = sh(exe, *extra, *c.split(), cwd=t); out = [z.returncode, z.stdout.replace(t.encode(), b'R'), z.stderr.replace(t.encode(), b'R')]
    if kind == 'write':
        # The files say it all: refs, their logs, settings and what is on disk. Only the index needs git to be read.
        for p, ds, fs in os.walk(os.path.dirname(t)):
            ds[:] = sorted(x for x in ds if x not in ('objects', 'hooks'))
            for f in sorted(fs):
                if f not in ('index', 'FETCH_HEAD', 'COMMIT_EDITMSG', 'gc.log', 'gc.pid') and not f.endswith('.lock') and os.path.exists(f'{p}/{f}'): out.append((f'{p}/{f}'.replace(t, 'R'), open(f'{p}/{f}', 'rb').read().replace(t.encode(), b'R')))
        # A new repository or a clean-up has files of its own kind, which other tests compare.
        if c.split()[0] in ('gc', 'init', 'clone', 'worktree'): del out[3:]
        out.append(sh(G, 'ls-files', '-s', cwd=t).stdout); shutil.rmtree(os.path.dirname(t))
    return out
CMDS = READ if kind == 'read' else WRITE; base = {}
def one(kv):
    tag = f'{abs(hash(kv))}'; out = []
    for w in 'go' if kind == 'read' else '': shutil.copytree(d, f'{B}/{w}{tag}', symlinks=True); sh(G, 'update-index', '-q', '--refresh', cwd=f'{B}/{w}{tag}')
    extra = ['-c', f'{kv[0]}={kv[1]}'] if kv else []
    for c in CMDS:
        if kv and c not in base: continue
        y = go(O, c, extra, 'o' + tag)
        # Where it hands over only the exit code matters: a setting that git refuses is git's to word.
        x = go(G, c, extra, 'g' + tag)
        if not kv: out.append((c, y[0] != 97 and x == y, x, y)); continue
        if y[0] == 97: x[0] in (0, 1) and out.append((c, 'hand')); continue
        # What isn't committed yet carries the time of day.
        if x != y and c.startswith('blame'): x = go(G, c, extra, 'g' + tag); y = go(O, c, extra, 'o' + tag)
        if x != y: out.append((c, 'differ', x, y))
    for w in 'go' if kind == 'read' else '': shutil.rmtree(f'{B}/{w}{tag}')
    return kv, out
for c, fine, x, y in one(())[1]:
    if fine: base[c] = 1
    else: print('without settings:', c, x[:3], y[:3])
with cf.ThreadPoolExecutor(int(os.environ.get('JOBS', 2))) as pool: R = list(pool.map(one, keys))
H, D = {}, {}
for kv, out in R:
    for o in out: (H if o[1] == 'hand' else D).setdefault('='.join(kv), []).append(o)
G2 = {}
for k, o in H.items(): G2.setdefault(tuple(c for c, *_ in o), []).append(k)
for cs, ks in sorted(G2.items(), key=lambda x: -len(x[0])): print(f'HAND {len(cs)}:', ', '.join(cs), '\n    ', ', '.join(ks))
for k, o in D.items(): print('DIFF', k, [c for c, *_ in o]); x, y = o[0][2:]; print('   ', [(str(p)[:260], str(q)[:260]) for p, q in zip(x, y) if p != q][:2])
print(f'settings {kind} {part}/{parts}: {len(keys)} values, {len(CMDS)} commands, {len(H)} settings hand something over, {len(D)} differ'); shutil.rmtree(B)
