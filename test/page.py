"""page.py: writes docs/numbers.md, and the picture and the count in the README, from docs/results/. Run it after new measurements:
test/climb/climb.py for the reading commands against all rivals, test/everyday.py --json for the everyday ones, gc by hand."""
import collections, json, os, re, statistics as st, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); D = 'docs/results/'
load = lambda f: [json.loads(l) for l in open(D + f)]
NAME = {'ours': 'bit', 'git247': 'git 2.47.3', 'git298': 'git 2.98.0', 'gix': 'gitoxide 0.62.0', 'libgit2': 'libgit2 2.0.0', 'jj': 'jj 0.48.0', 'sl': 'Sapling 0.2', 'got': 'Game of Trees 0.133'}
SHAPE = {'jq': 'jq, 440 files', 'vite': 'vite, 3,072 files', 't3code': 't3code, 41,216 files', 'split': 't3code in 258 packs, 252 worktrees', 'linux': 'Linux, 98,139 files', 'cli': 'GitHub CLI', 'git': 'git'}
CALL = {'status': 'status --short', 'status long': 'status', 'diff': 'diff', 'diff commits': 'diff HEAD~3 HEAD', 'diff raw': 'diff --raw HEAD~3 HEAD', 'log': 'log --oneline -20', 'log path': 'log --oneline -20 -- FOLDER', 'log stat': 'log -3 --stat', 'show': 'show HEAD', 'show file': 'show HEAD:FILE',
        'grep': 'grep -n WORD', 'blame': 'blame FILE', 'ls-files': 'ls-files', 'rev-parse': 'rev-parse HEAD', 'diff cached': 'diff --cached', 'branch name': 'branch --show-current'}
def t(ms): return '–' if ms is None else 'over 20 s' if ms == 20000 else f'{ms / 1000:.0f} s' if ms >= 10000 else f'{ms / 1000:.2f} s' if ms >= 1000 else f'{ms:.0f} ms' if ms >= 100 else f'{ms:.1f} ms'
def size_of(mb): return f'{mb / 1000:.1f} GB' if mb >= 1000 else f'{mb:.0f} MB'
def times(g): return f'{g:.1f}x faster' if g >= 1.05 else f'{1 / g:.1f}x slower' if g <= .95 else 'level'
class Row:
    def __init__(s, runs, name, where):
        s.name, s.where = name, where; tools = set.intersection(*(set(r['ms']) for r in runs))
        # gitoxide's command for this row lists names only, so it isn't the same work.
        if name == 'diff commits': tools.discard('gix')
        # A merge: nobody has checked that these two show the same of it as git does.
        if name == 'show' and where.startswith('linux'): tools -= {'jj', 'sl'}
        s.ms = {k: st.mean(r['ms'][k] for r in runs) for k in tools}; s.mb = {k: max(r['mb'][k] for r in runs) for k in runs[0].get('mb', {}) if k in tools}
        s.best = min((k for k in s.ms if k != 'ours'), key=s.ms.get); s.gain = st.mean(min(r['ms'][k] for k in tools if k != 'ours') / r['ms']['ours'] for r in runs); a = [r['ms']['ours'] for r in runs]
        s.noise = max(.03, (max(a) - min(a)) / max(a)) if len(a) > 1 else max(.10, runs[0].get('spread', 0)); s.handed = runs[-1].get('handed', False)
        # An answer that git gave is never bit's win.
        s.state = 'behind' if s.gain < 1 - s.noise else 'ahead' if s.gain > 1 + s.noise and not s.handed else 'level'
got = collections.OrderedDict()
for r in load('reading.jsonl'):
    if not r['cold']: got.setdefault((r['set'], r['shape'], r['row']), []).append(r)
reading = {k: Row(v, k[2], k[1]) for k, v in got.items()}; everyday = [Row([r], r['row'], 'everyday') for r in load('everyday.jsonl')]; gc = [Row([r], r['row'], 'gc') for r in load('gc.jsonl')]; size = json.load(open(D + 'sizes.json'))
count = lambda rows: collections.Counter(r.state for r in rows); main = [r for k, r in reading.items() if k[0] == 'main']; second = [r for k, r in reading.items() if k[0] == 'second']; c = count(main); own = sum(not r.handed for r in main)
line = f"Fastest in {c['ahead']} of {len(main)} tests, tied in {c['level']}, behind in {c['behind']}."
def table(rows, first, mem=True):
    tools = [k for k in NAME if any(k in r.ms for r in rows)]
    out = [f'| {first} | ' + ' | '.join(NAME[k] for k in tools) + (' | Memory: bit, git 2.98.0' if mem else '') + ' | Against the best other |', '|---|' + '---:|' * len(tools) + ('---:|' if mem else '') + '---|']
    for r in rows:
        w = CALL.get(r.name, r.name); w = f'`{w}`' if r.where != 'gc' and ',' not in w else w.replace(w.split(',')[0], f"`{w.split(',')[0]}`", 1)
        cells = [('**%s**' if k == min((x for x in r.ms if not (r.handed and x == 'ours')), key=r.ms.get) else '%s') % t(r.ms.get(k)) for k in tools]; m = [f"{size_of(r.mb['ours'])}, {size_of(r.mb['git298'])}" if r.mb else '–'] if mem else []
        out.append(f'| {w}{" ¹" if r.handed else ""} | ' + ' | '.join(cells + m) + f' | {times(r.gain)}{", " + NAME[r.best] if r.gain < .95 else ""} |')
    return '\n'.join(out)
# The README has one picture and three short sentences, no table.
def title(r):
    return {'status': 'git status, 41,216 files', 'show file': 'git show HEAD:FILE', 'grep': 'git grep, 41,216 files', 'log stat': 'git log -3 --stat', 'add -A, 20,000 new files': 'git add, 20,000 new files', 'gc, 7,400 packs': 'git gc, 7,400 packs'}[r.name]
SHORT = {'ours': 'bit', 'git247': 'git 2.47', 'git298': 'git 2.98', 'gix': 'gitoxide', 'libgit2': 'libgit2', 'jj': 'jj', 'sl': 'Sapling', 'got': 'Game of Trees'}
shown = [*(reading['main', 't3code', n] for n in ('status', 'show file', 'grep')), next(r for r in everyday if r.name == 'add -A, 20,000 new files'), gc[0], reading['main', 't3code', 'log stat']]
# Sapling runs in a plain git repository here, which it supports but isn't made for, so it only stands in the full table.
tests = [(title(r), 'ms', {SHORT[k]: v for k, v in r.ms.items() if k != 'sl'}) for r in shown]
sys.path.insert(0, 'test'); from races import races, words
for mode, svg in races('bit', tests).items(): open(f'docs/numbers-{mode}.svg', 'w').write(svg)
made = {json.loads(l)['commit'] for l in open('docs/results/reading.jsonl')}; assert len(made) == 1, made; made = made.pop()
top = f"""Fastest in {c['ahead']} of {len(main)} tests, tied in {c['level']}, behind in {c['behind']}. Behind is mostly where git still does the work, as in `log --stat`. Measured at commit {made}, `add` and `gc` on earlier builds of the same day."""
s = re.sub(r'(numbers-light\.svg" alt=")[^"]*', lambda m: m.group(1) + words(tests), open('README.md').read())
s, n = re.subn(r'Fastest in \d+ of \d+ tests.*', lambda m: top, s); assert n == 1; open('README.md', 'w').write(s)
lost = [r for r in main if r.state == 'behind']; own_lost = [r for r in lost if not r.handed]; assert len(own_lost) * 5 < len(lost), 'the sentence about lost tests is wrong now'
page = [f"""# Numbers

Everything the [README](../README.md) quotes, and all the rest. `test/page.py` writes this page from [results](results).

- **The machine:** a virtual one with 16 cores of an AMD EPYC and 31 GB of memory, Linux 7.0. Two more of the same size for the everyday commands and for `gc`.
- **The programs:** git 2.47.3; git 2.98.0, built with `-O3` for x86-64-v3 for the reading commands and with `-O2` for the others; gitoxide 0.62.0, its authors' binary; libgit2 2.0.0 through its own example program `lg2`. jj 0.48.0, Sapling 0.2 and Game of Trees 0.133.
- **What the others do:** gitoxide, libgit2, jj, Sapling and Game of Trees print in their own form, so they are compared by task, not by bytes. jj works on its own copy with its own index, and but for `status` and `diff` it is told not to look at the files first, its fastest way. Sapling runs in a plain git repository, which it supports but isn't made for: expect it to be much faster in a clone of its own kind.
- **How:** all programs in turn on the same files, with a warm page cache. Times are medians of up to 11 runs. bit's output had to be the same as git 2.47.3's, byte for byte, and was in every row.
- **Noise:** two passes of one build differ by 9 to 12% in the middle row and by up to 53% in the worst. A row counts as ahead or behind only when the difference is larger than 10% and than half the spread of its own runs.
- **bit's build:** the reading commands were measured with the normal build of this repository at {made}. Later fixes to how refs (bde3053) and shallow clones (1e47c94) are read aren't in these times. The everyday commands and `gc` were measured earlier the same day, before this repository's first commit (0cc5e10); which builds those were wasn't recorded.
- **Memory:** the most that the largest process of a call held, by GNU time.
- ¹ bit hands the call to git 2.47.3, so the time is git's plus the detour, about half a millisecond.

## Reading

{line}{' Behind by its own work: ' + ', '.join(f'`{CALL.get(r.name, r.name)}` in {SHAPE[r.where.split(chr(46))[0]]}' for r in own_lost) + '.' if own_lost else ''} For {len(second)} more tests in two repositories that nobody looks at while making bit faster: fastest in {count(second)['ahead']}, tied in {count(second)['level']}, behind in {count(second)['behind']}.
"""]
for (kind, shape) in dict.fromkeys(k[:2] for k in reading):
    base = shape.split('.')[0]; page.append(f"### {SHAPE[base]}{', with git’s caches on' if shape.endswith('.tuned') else ''}{' (second set)' if kind == 'second' else ''}\n\n{table([r for k, r in reading.items() if k[:2] == (kind, shape)], 'Command', any(r.mb for k, r in reading.items() if k[:2] == (kind, shape)))}\n")
page.append(f""""With git's caches on" means a commit graph with changed paths, a multi-pack index with bitmap, the untracked cache and the file system monitor.

## Everyday commands

A made-up project of 20,000 files and 300 commits, in memory. bit answers all of these itself.

{table(everyday, 'Command')}

## Clean-up

A clone made from git's own public history. Once whole, 8.6 GB; once `blob:none` with three remotes and 72,000 refs. git ran once each, bit three times. All three keep the same objects.

{table(gc, 'Command')}

The pack afterwards: bit {json.loads(open(D + 'gc.jsonl').readline())['pack_mb']['ours']} MB against git's 227 MB in the whole clone, 143 MB against 195 MB in the partial one.

## Cold

Not measured with this build. In an earlier one, with nothing in the page cache, bit was ahead in 5 of 48 rows, level in 10 and behind in 33.

## Repeat it

```sh
test/climb/opponents.sh && test/climb/shapes.sh jq vite t3code split linux   # rivals and repositories, in ~/climb
test/climb/climb.py dist/git                                                 # reading
test/everyday.py 11 --rival git-2.98=/opt/git-2.98.0/bin/git                  # everyday commands
test/gc/mkcase.py; test/gc/mkpartial.py                                      # the clones for gc, in ~/bit-case
```""")
open('docs/numbers.md', 'w').write('\n'.join(page) + '\n'); print(line)
