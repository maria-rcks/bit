# `git remote` forms on random configs, ours against the real git: output, errors, status. The stand-in for the original marks calls we passed on. Args: seed seconds
import os, random, subprocess, sys, tempfile, time
seed, secs = int(sys.argv[1]), float(sys.argv[2]); r = random.Random(seed); G = os.environ.get('GIT', '/opt/git-2.47.3/bin/git'); O = os.environ.get('BIT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/dist/git')
d = tempfile.mkdtemp(prefix='rf', dir='/dev/shm'); H = d + '/h'; os.mkdir(H); mark = d + '/mark'; W = d + '/pass'
open(W, 'w').write('#!/bin/sh\necho x >> %s\nexec %s "$@"\n' % (mark, G)); os.chmod(W, 0o755)
env = dict(PATH='/usr/bin:/bin', HOME=H, BLOOD_GIT_ORIGINAL=W); R = d + '/r'; subprocess.run([G, 'init', '-q', R], env=env, check=True); base = open(R + '/.git/config').read(); os.mkdir(R + '/sub')
names = ['origin', 'fork', 'up.stream', 'Origin', 'a b', 'x"y', 'é', 'z\\\\w', 'o', '/bad', '']; urls = ['https://github.com/a/b.git', 'git@github.com:a/b', 'gh:a/b', 'ssh://h/x', '../rel', '/abs/p', 'gh:', '']
def val(v): return r.choice([v, '"%s"' % v, v + ' ; note', '"%s" # note' % v]) if v and '"' not in v else v
def cfg():
    s = ''
    if r.random() < .5:                                      # what clones and people write
        for n in r.sample(names[:7], r.randrange(1, 4)): s += '[remote "%s"]\n\turl = %s\n\tfetch = +refs/heads/*:refs/remotes/%s/*\n' % (n.replace('"', '\\"'), r.choice(urls[:6]), 'o') + r.choice(['', '\tpushurl = %s\n' % r.choice(urls[:6]), '\tpartialclonefilter = tree:0\n', '\tpromisor = true\n'])
        return s + r.choice(['', '', '[url "https://github.com/"]\n\tinsteadOf = gh:\n', '[url "git@github.com:"]\n\tpushInsteadOf = https://github.com/\n'])
    for _ in range(r.randrange(0, 6)):
        n = r.choice(names[:4] if r.random() < .8 else names); s += r.choice(['[remote "%s"]\n', '[Remote "%s"]\n']) % n.replace('"', '\\"')
        for _ in range(r.randrange(0, 4)):
            k = r.choice(['url', 'url', 'url', 'URL', 'pushurl', 'fetch', 'fetch', 'partialclonefilter', 'prune', 'tagopt', 'gh-resolved', 'mirror', 'vcs'] if r.random() < .95 else ['url\n#'])
            v = {'fetch': r.choice(['+refs/heads/*:refs/remotes/o/*', 'refs/heads/main:refs/remotes/o/main', 'bad::spec', 'refs/heads/*:refs/x']), 'partialclonefilter': 'blob:none', 'prune': r.choice(['true', 'false', 'maybe', 'yes']), 'mirror': 'true', 'tagopt': '--no-tags', 'gh-resolved': 'base', 'vcs': 'hg'}.get(k, r.choice(urls[:6] if r.random() < .93 else urls))
            s += '\t%s = %s\n' % (k, val(v)) if r.random() < .98 else '\t%s\n' % k
    for _ in range(r.randrange(0, 3)): s += '[url "%s"]\n\t%s = %s\n' % (r.choice(['https://github.com/', 'git@github.com:', 'X']), r.choice(['insteadOf', 'pushInsteadOf']), r.choice(['gh:', 'https://github.com/', 'https://', 'git@github.com:', 'gh:a']))
    return s
n = own = 0; bad = []; t0 = time.time()
while time.time() - t0 < secs and len(bad) < 3:
    open(R + '/.git/config', 'w').write(base + cfg()); inc = cfg(); open(H + '/more', 'w').write(inc); open(H + '/.gitconfig', 'w').write(cfg() if r.random() < .3 else r.choice(['[include]\n\tpath = more\n', '[includeIf "gitdir:%s/"]\n\tpath = more\n' % d, '[includeIf "gitdir:/none/"]\n\tpath = ~/more\n']) if r.random() < .4 else '')
    for a in ([], ['-v'], ['get-url', r.choice(names[:5])], ['get-url', r.choice(['--push', '--all']), r.choice(names[:4])], ['get-url', '--all', '--push', 'origin']):
        a = ['remote'] + a; cwd = r.choice([R, R + '/sub', d]); 
        if r.random() < .15: a = ['-c', r.choice(['remote.extra.url=/x', 'url.https://github.com/.insteadOf=gh:', 'user.name=x', 'remote.origin.pushurl=/p', 'core.x'])] + a
        if cwd == d or r.random() < .3: a = ['-C', r.choice([R, 'sub', '.'])] + a
        if os.path.exists(mark): os.unlink(mark)
        x = subprocess.run([G] + a, cwd=cwd, env=env, capture_output=True); y = subprocess.run([O] + a, cwd=cwd, env=env, capture_output=True); n += 1; own += not os.path.exists(mark)
        if (x.returncode, x.stdout, x.stderr) != (y.returncode, y.stdout, y.stderr): bad.append((a, x.returncode, y.returncode, x.stdout[-150:], y.stdout[-150:], x.stderr[-100:], y.stderr[-100:], open(R + '/.git/config').read()[len(base):]))
print('seed', seed, 'calls', n, 'answered by us', own, 'bad', bad[:1])
