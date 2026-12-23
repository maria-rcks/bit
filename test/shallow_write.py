"""shallow_write.py PROGRAM SECONDS [SEED]: commands that write a commit, in repositories whose history ends early. Git leaves out the parents of a commit that `.git/shallow` names, so whatever is
made from its parents has to leave them out too. Clones with --depth, whole clones that a fetch made shallow later (the old commits are still there), several edges, merges across an edge. Each command runs
in copies of one repository, by git and by PROGRAM; exit code, words, refs, logs, index, files and every new commit's bytes have to be the same.
Commits that nothing refers to don't count: before a merge git stores a copy of uncommitted changes, ours doesn't. LIVE=PATH runs a third copy with another program, such as
the last release, and says what got worse against it. ONLY=N shows one case, KEEP=1 leaves its folders. Made-up data."""
import collections, concurrent.futures as cf, os, random, re, shutil, subprocess, sys, tempfile, time
G = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); G = G if os.path.exists(G) else '/opt/git-real/bin/git'; O = os.path.abspath(sys.argv[1]); LIVE = os.environ.get('LIVE'); LONG = float(sys.argv[2]); SEED = int(sys.argv[3]) if sys.argv[3:] else random.randrange(10**6); ONLY = os.environ.get('ONLY')
d = tempfile.mkdtemp(prefix='shw-', dir='/dev/shm'); open(d + '/orig', 'w').write('#!/bin/sh\nfor a; do case $a in -C|-c) ;; *) echo "$a" >> "$HANDOFF"; break;; esac; done\nexec %s "$@"\n' % G); os.chmod(d + '/orig', 0o755)
BASE = {'PATH': '/usr/bin:/bin', 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_ORIGINAL': d + '/orig', 'GIT_EDITOR': 'true', 'GIT_TERMINAL_PROMPT': '0', 'LANG': 'C.UTF-8'}
def run(exe, *a, cwd, env): p = subprocess.run([exe, *a], cwd=cwd, env=env, capture_output=True, stdin=subprocess.DEVNULL, timeout=60); return p.returncode, p.stdout.decode('utf-8', 'replace'), p.stderr.decode('utf-8', 'replace')
class Case:
    def __init__(c, k): c.k = k; c.r = random.Random(SEED * 1000003 + k); c.top = f'{d}/{k}'; os.mkdir(c.top); os.mkdir(c.top + '/home'); open(c.top + '/home/.gitconfig', 'w').write('[user]\n\tname = Ann\n\temail = ann@x.org\n[advice]\n\tdetachedHead = false\n'); c.clock = 1700000000; c.env = {**BASE, 'HOME': c.top + '/home'}
    def g(c, *a, cwd, ok=True):
        c.clock += c.r.randrange(1, 99); t = f'{c.clock} +0100'; s, o, e = run(G, *a, cwd=cwd, env={**c.env, 'GIT_AUTHOR_DATE': t, 'GIT_COMMITTER_DATE': t}); assert s == 0 or not ok, (a, s, e); return o.strip()
    def edit(c, w, n=1):
        for _ in range(n): p = f'{w}/' + c.r.choice(['a', 'b', 'c', 's/d', 's/e']); os.makedirs(os.path.dirname(p), exist_ok=True); s = open(p).read().split('\n') if os.path.exists(p) else [str(i) for i in range(12)]; s[c.r.randrange(len(s))] = str(c.r.random()); open(p, 'w').write('\n'.join(s))
    def commit(c, w, m): c.edit(w, c.r.randrange(1, 3)); c.g('add', '-A', cwd=w); c.g('commit', '-qm', m, '--allow-empty', cwd=w)
    def grow(c, w, n, tag):
        for i in range(n):
            x = c.r.random(); names = c.g('for-each-ref', '--format=%(refname:short)', 'refs/heads', cwd=w).split()
            if x < .2 and len(names) < 5: c.g('checkout', '-qb', f'{tag}{i}', cwd=w); c.commit(w, f'{tag} {i}')
            elif x < .4: c.g('checkout', '-q', c.r.choice(names), cwd=w); c.commit(w, f'{tag} {i}')
            elif x < .65 and len(names) > 1:
                s, _, _ = run(G, 'merge', '-q', '--no-edit', *c.r.choice([[], ['--no-ff']]), '-X', c.r.choice(['ours', 'theirs']), c.r.choice(names), cwd=w, env={**c.env, 'GIT_COMMITTER_DATE': f'{c.clock} +0100', 'GIT_AUTHOR_DATE': f'{c.clock} +0100'})
                if s: c.g('merge', '--abort', cwd=w, ok=False); c.g('reset', '-q', '--hard', cwd=w)
            else: c.commit(w, f'{tag} {i}')
    def build(c):
        r = c.r; o = c.top + '/o'; os.mkdir(o); c.g('init', '-q', '-b', 'main', cwd=o); c.commit(o, 'first'); c.grow(o, r.randrange(3, 16), 'x'); c.g('checkout', '-q', 'main', cwd=o); w = c.top + '/w'; n = str(r.randrange(1, 6)); u = 'file://' + o
        how = r.choice(['depth', 'depth', 'later', 'later', 'edges', 'edges', 'whole']); c.how = how; many = r.choice([[], ['--no-single-branch']])
        c.g('clone', '-q', *(['--depth', n, *many] if how == 'depth' else []), u, w, cwd=c.top)
        if r.random() < .5: c.g('checkout', '-q', r.choice(c.g('for-each-ref', '--format=%(refname:lstrip=3)', 'refs/remotes/origin', cwd=w).replace('HEAD', 'main').split()), cwd=w, ok=False)
        if how == 'whole' or how == 'later' and r.random() < .4: c.grow(w, r.randrange(1, 4), 'y')
        if how == 'later': c.g('fetch', '-q', '--depth', n, *r.choice([[], ['origin', '+refs/heads/*:refs/remotes/origin/*']]), cwd=w)
        if how == 'edges': ids = c.g('rev-list', '--all', cwd=w).split(); open(w + '/.git/shallow', 'w').write(''.join(sorted(i + '\n' for i in r.sample(ids, min(len(ids), r.randrange(1, 7))))))
        if how != 'whole' and r.random() < .35: c.grow(w, r.randrange(1, 4), 'z')
        if r.random() < .5:   # to stand on an edge, or right after it
            e = open(w + '/.git/shallow').read().split() if os.path.exists(w + '/.git/shallow') else []; e = [x for x in e if run(G, 'cat-file', '-e', x, cwd=w, env=c.env)[0] == 0]
            if e: c.g('checkout', '-q', *r.choice([['--detach'], ['-B', 'edge']]), r.choice(e), cwd=w, ok=False); [c.commit(w, 'after') for _ in range(r.choice([0, 0, 1]))]
        if r.random() < .2: c.g('gc', '-q', cwd=w, ok=False)
        if r.random() < .3: c.g('commit-graph', 'write', '--reachable', cwd=w, ok=False)
        x = r.random()
        if x < .6: c.edit(w, r.randrange(1, 3))
        if x < .4: c.g('add', '-A', cwd=w)
        if x < .15: c.edit(w)
        refs = c.g('for-each-ref', '--format=%(refname:short)', cwd=w).split(); refs = [x for x in refs if x != 'origin'] or ['main']; to = r.choice(refs + ['HEAD~1', 'HEAD~2', 'HEAD^2', '@{-1}', 'FETCH_HEAD', r.choice(c.g('rev-list', '--all', cwd=w).split())])
        return w, r.choice([['commit', '--amend', '-m', 'new'], ['commit', '--amend', '--no-edit'], ['commit', '-a', '--amend', '--no-edit'], ['commit', '--amend', '--no-edit', '--allow-empty', '-q'], ['commit', '--amend', '--reset-author', '--no-edit'], ['commit', '--amend', '-m', 'new', '--', 'a'], ['commit', '-m', 'more'], ['commit', '-am', 'more'], ['commit', '--allow-empty', '-m', 'none'],
            ['merge', to], ['merge', '--no-edit', to], ['merge', '--no-ff', '-m', 'join', to], ['merge', '--ff-only', to], ['merge', '--squash', to], ['merge', '-q', '-X', 'theirs', '--no-edit', to], ['stash'], ['stash', 'push', '-m', 'wip'], ['stash', 'push', '-u'], ['stash', 'push', '-k'], ['STASH', 'pop'], ['STASH', 'apply'], ['STASH', 'show', '-p'], ['STASH', 'drop'], ['cherry-pick', to], ['cherry-pick', '-x', to], ['cherry-pick', '-m1', to], ['revert', '--no-edit', to], ['revert', '--no-edit', 'HEAD'],
            ['tag', '-a', '-m', 'note', 'v1', to], ['branch', 'n1', to], ['branch', '-d', to], ['checkout', to], ['checkout', '-b', 'n2', to], ['switch', '-c', 'n3', to], ['switch', '--detach', to], ['reset', '--soft', to], ['reset', to], ['commit-tree', '-p', to, '-m', 'x', 'HEAD^{tree}'], ['worktree', 'add', '../wt', to], ['rebase', to], ['pull', '--no-rebase', '--no-edit'], ['pull', '--rebase']])
    def look(c, w, exe, a, slow, dates):
        """What the command did and said. A new commit's name stands for its content, since the clock may be in it."""
        env = {**c.env, 'HANDOFF': w + '.hand', **({'BLOOD_GIT_SLOW': '1'} if slow else {}), **({'GIT_AUTHOR_DATE': '1800000000 +0200', 'GIT_COMMITTER_DATE': '1800000000 +0200'} if dates else {})}; open(w + '.hand', 'w').close(); q = lambda *b: run(G, *b, cwd=w, env=c.env)[1]
        objects = lambda: set(q('cat-file', '--batch-all-objects', '--batch-check=%(objectname) %(objecttype)', '--unordered').split('\n')); old = objects(); began = int(time.time()) - 2
        if a[0] == 'STASH': run(G, 'stash', cwd=w, env={**c.env, 'GIT_AUTHOR_DATE': '1790000000 +0200', 'GIT_COMMITTER_DATE': '1790000000 +0200'}); a = ['stash', *a[1:]]; old = objects()
        s, o, e = run(exe, *a, cwd=w, env=env); new = {l.split()[0] for l in objects() - old if l.endswith((' commit', ' tag'))}; known = {}
        def told(t): return re.sub(r'\b[0-9a-f]{7,40}\b', lambda m: next(('<' + content(i) + '>' if len(m[0]) == 40 else '<new>' for i in new if i.startswith(m[0])), m[0]), re.sub(r'\b1[789]\d{8} [+-]\d{4}\b', lambda m: 'NOW' if int(m[0][:10]) >= began and m[0][:10] not in ('1790000000', '1800000000') else m[0], re.sub(r'Date: .* %s [+-]\d{4}' % time.gmtime().tm_year, 'Date: NOW', t) if not dates else t))
        def content(i):
            if i not in known: known[i] = '...'; known[i] = told(q('cat-file', '-p', i))
            return known[i]
        logs = ''.join(f'== {os.path.relpath(p, w)}\n{open(p).read()}' for b, _, fs in sorted(os.walk(w + '/.git/logs')) for p in sorted(f'{b}/{f}' for f in fs)); files = {os.path.relpath(f'{b}/{f}', w): open(f'{b}/{f}', 'rb').read() for b, ds, fs in os.walk(w) if '/.git' not in b for f in fs if f != '.git'}
        shut = lambda t: t.replace(w, 'W').replace(os.path.dirname(w), 'UP'); heads = {n: told(open(f'{w}/.git/{n}').read()) for n in ('HEAD', 'MERGE_HEAD', 'MERGE_MSG', 'CHERRY_PICK_HEAD', 'REVERT_HEAD', 'ORIG_HEAD', 'SQUASH_MSG', 'shallow') if os.path.exists(f'{w}/.git/{n}')}
        got = {'exit': s, 'out': shut(told(o)), 'err': shut(told(e)), 'commits': sorted(content(i) for i in new & set(q('rev-list', '--all', '--reflog', 'HEAD').split())), 'refs': told(q('for-each-ref', '--format=%(objectname) %(refname) %(symref)')), 'logs': shut(told(logs)), 'heads': heads, 'index': q('ls-files', '-s'), 'files': files, 'fsck': sorted(l for l in shut(told(q('fsck', '--no-dangling', '--connectivity-only'))).split('\n'))}
        return got, ' '.join(open(w + '.hand').read().split())
    def compare(c):
        w, a = c.build(); slow = c.r.random() < .5; dates = c.r.random() < .3; sides = [('git', G), ('ours', O)] + ([('live', LIVE)] if LIVE else []); got = {}; hand = {}
        for n, exe in sides:
            t = f'{c.top}/{n}'; os.mkdir(t); subprocess.run(['cp', '-a', w, t + '/r'], check=True); subprocess.run([G, 'update-index', '-q', '--refresh'], cwd=t + '/r', env=c.env, capture_output=True); got[n], hand[n] = c.look(t + '/r', exe, a, slow, dates)
        bad = {n: [k for k in got['git'] if got['git'][k] != got[n][k]] for n in hand if n != 'git'}; at = c.g('rev-parse', 'HEAD', cwd=w); e = w + '/.git/shallow'; on = os.path.exists(e) and at in open(e).read(); show = ''
        if ONLY: show = '\n'.join(f'--- {n} {k}\n    git:  {got["git"][k]!r}\n    {n}: {got[n][k]!r}'[:3000] for n in bad for k in bad[n])
        if not os.environ.get('KEEP'): shutil.rmtree(c.top)
        return c.k, c.how + (', on the edge' if on else ''), a, bad, hand, got['git']['exit'], bool(got['git']['commits']), show
def one(k):
    try: return Case(k).compare()
    except (AssertionError, subprocess.TimeoutExpired, OSError) as e: return k, 'broken', [repr(e)[:300]], {}, {}, 0, False, ''
if __name__ == '__main__':
    end = time.time() + LONG; n = collections.Counter(); wrong = []; broken = []; ours = collections.Counter(); k = 0
    with cf.ProcessPoolExecutor(1 if ONLY else os.cpu_count()) as pool:
        todo = [int(ONLY)] if ONLY else None; running = set()
        while todo or running or not ONLY and time.time() < end:
            while todo or not ONLY and time.time() < end and len(running) < os.cpu_count() * 2: x = todo.pop() if todo else k; k += 1; running.add(pool.submit(one, x))
            done, running = cf.wait(running, return_when=cf.FIRST_COMPLETED)
            for f in done:
                k_, how, a, bad, hand, code, made, show = f.result()
                if how == 'broken': broken.append((k_, a)); continue
                n['cases'] += 1; n['with a new commit'] += made; n[how] += 1; n['handed over'] += bool(hand['ours']); ours[a[0].lower()] += not hand['ours']
                if show: print(' '.join(a), '|', how, '| handed over:', hand, '\n' + show)
                if bad['ours']: wrong.append((k_, how, a, bad['ours'], hand['ours'], None if not LIVE else 'other too' if bad['live'] else 'WORSE than other'))
                n['live wrong'] += bool(bad.get('live'))
    seen = collections.Counter((' '.join(w[2][:2]), w[5]) for w in wrong); [print(f'{v} x {c}{" | " + l if l else ""}') for (c, l), v in seen.most_common()]; [print('  ', *w, sep=' | ') for w in wrong[:int(os.environ.get('SHOW', 12))]]; [print('   broken', *b) for b in broken[:3]]
    print('answered by ours:', dict(ours.most_common())); print(f'shallow_write: seed {SEED}, {dict(n)}, {len(broken)} broken, {len(wrong)} wrong, {sum(w[5] == "WORSE than other" for w in wrong)} worse than the other')
    if not os.environ.get('KEEP'): shutil.rmtree(d, ignore_errors=True)
    sys.exit(bool(wrong) or n['cases'] == 0 or len(broken) > n['cases'] / 20)
