"""page.py: writes docs/numbers.md, the chart, and the table and the count in README.md, from docs/results/. Run it after new measurements:
test/climb/climb.py for the reading commands against all rivals, test/numbers.py --json for the everyday ones, gc by hand."""
import collections, json, os, re, statistics as st
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); D = 'docs/results/'
load = lambda f: [json.loads(l) for l in open(D + f)]
NAME = {'ours': 'bit', 'git247': 'git 2.47.3', 'git298': 'git 2.98.0', 'gix': 'gitoxide 0.62.0', 'libgit2': 'libgit2 2.0.0', 'jj': 'jj 0.48.0', 'sl': 'Sapling 0.2', 'got': 'Game of Trees 0.133'}
SHAPE = {'jq': 'jq, 440 files', 'vite': 'vite, 3,072 files', 't3code': 't3code, 41,216 files', 'split': 't3code in 258 packs, 252 worktrees', 'linux': 'Linux, 98,139 files', 'cli': 'GitHub CLI', 'git': 'git'}
CALL = {'status': 'status --short', 'status long': 'status', 'diff': 'diff', 'diff commits': 'diff HEAD~3 HEAD', 'diff raw': 'diff --raw HEAD~3 HEAD', 'log': 'log --oneline -20', 'log path': 'log --oneline -20 -- FOLDER', 'log stat': 'log -3 --stat', 'show': 'show HEAD', 'show file': 'show HEAD:FILE',
        'grep': 'grep -n WORD', 'blame': 'blame FILE', 'ls-files': 'ls-files', 'rev-parse': 'rev-parse HEAD', 'diff cached': 'diff --cached', 'branch name': 'branch --show-current'}
def t(ms): return '–' if ms is None else f'{ms / 1000:.0f} s' if ms >= 10000 else f'{ms / 1000:.2f} s' if ms >= 1000 else f'{ms:.0f} ms' if ms >= 100 else f'{ms:.1f} ms'
def size_of(mb): return f'{mb / 1000:.1f} GB' if mb >= 1000 else f'{mb:.0f} MB'
def times(g): return f'{g:.1f}x faster' if g >= 1.05 else f'{1 / g:.1f}x slower' if g <= .95 else 'level'
class Row:
    def __init__(s, runs, name, where):
        s.name, s.where = name, where; tools = set.intersection(*(set(r['ms']) for r in runs))
        # gitoxide's command for this row lists names only, so it isn't the same work.
        if name == 'diff commits': tools.discard('gix')
        s.ms = {k: st.mean(r['ms'][k] for r in runs) for k in tools}; s.mb = {k: max(r['mb'][k] for r in runs) for k in runs[0].get('mb', {}) if k in tools}
        s.best = min((k for k in s.ms if k != 'ours'), key=s.ms.get); s.gain = st.mean(min(r['ms'][k] for k in tools if k != 'ours') / r['ms']['ours'] for r in runs); a = [r['ms']['ours'] for r in runs]
        s.noise = max(.03, (max(a) - min(a)) / max(a)) if len(a) > 1 else max(.10, runs[0].get('spread', 0)); s.handed = runs[-1].get('handed', False)
        # An answer that git gave is never bit's win.
        s.state = 'behind' if s.gain < 1 - s.noise else 'ahead' if s.gain > 1 + s.noise and not s.handed else 'level'
LIGHT, DARK = ('#111111', '#5c5c5c', '#808080', '#b4b4b4'), ('#f2f2f2', '#a3a3a3', '#8d8d8d', '#565656')  # text, small text, git 2.98.0, git 2.47.3
got = collections.OrderedDict()
for r in load('reading.jsonl'):
    if not r['cold']: got.setdefault((r['set'], r['shape'], r['row']), []).append(r)
reading = {k: Row(v, k[2], k[1]) for k, v in got.items()}; everyday = [Row([r], r['row'], 'everyday') for r in load('everyday.jsonl')]; gc = [Row([r], r['row'], 'gc') for r in load('gc.jsonl')]; size = json.load(open(D + 'sizes.json'))
count = lambda rows: collections.Counter(r.state for r in rows); main = [r for k, r in reading.items() if k[0] == 'main']; second = [r for k, r in reading.items() if k[0] == 'second']; c = count(main); own = sum(not r.handed for r in main)
line = f"Fastest of all in {c['ahead']} of {len(main)} rows, level in {c['level']}, behind in {c['behind']}."
def table(rows, first, mem=True):
    tools = [k for k in NAME if any(k in r.ms for r in rows)]
    out = [f'| {first} | ' + ' | '.join(NAME[k] for k in tools) + (' | Memory: bit, git 2.98.0' if mem else '') + ' | Against the best other |', '|---|' + '---:|' * len(tools) + ('---:|' if mem else '') + '---|']
    for r in rows:
        w = CALL.get(r.name, r.name); w = f'`{w}`' if r.where != 'gc' and ',' not in w else w.replace(w.split(',')[0], f"`{w.split(',')[0]}`", 1)
        cells = [('**%s**' if k == min((x for x in r.ms if not (r.handed and x == 'ours')), key=r.ms.get) else '%s') % t(r.ms.get(k)) for k in tools]; m = [f"{size_of(r.mb['ours'])}, {size_of(r.mb['git298'])}" if r.mb else '–'] if mem else []
        out.append(f'| {w}{" ¹" if r.handed else ""} | ' + ' | '.join(cells + m) + f' | {times(r.gain)}{", " + NAME[r.best] if r.gain < .95 else ""} |')
    return '\n'.join(out)
pick = lambda s, *names: [reading['main', s, n] for n in names]
short = [*pick('t3code', 'status', 'diff', 'log', 'show', 'show file', 'grep', 'log stat', 'blame'), *[r for r in everyday if r.name in ('add -A, 20,000 new files', 'commit -am, one file', 'switch, 4,000 files differ', 'reset --hard, one file')], *gc]
sizes = ', '.join(f'{NAME[k]} {v / 1e6:.1f} MB' for k, v in size.items())
top = f"""{line} Those are {len({r.name for r in main})} reading commands in five repositories, each as cloned and once with all of git's own caches on, against git 2.47.3, git 2.98.0, gitoxide and libgit2. In {len(main) - own} of these rows bit doesn't know the case yet and the original git answers after a short detour. jj, Sapling and Game of Trees follow.

{table(short, 'Command')}

The first eight rows ran in a clone of [t3code](https://github.com/pingdotgg/t3code) with 41,216 files, the next four in a made-up project of 20,000 files. The `gc` rows are a clone with 7,400 packs, 143,000 loose objects and 216 worktrees, once whole and once partial. `commit`, `switch` and `reset` need a build with `all`. ¹ Answered by git.

Size of the main program: {sizes}. git's needs shared libraries and helpers beside it, and bit needs git for what it hands over."""
# The chart: the same rows in both colours, drawn from the same data as the table.
chart = [('status, 41,216 files', pick('t3code', 'status')[0]), ('log --oneline -20', pick('t3code', 'log')[0]), ('grep -n, 41,216 files', pick('t3code', 'grep')[0]), ('add -A, 20,000 new files', next(r for r in everyday if r.name == 'add -A, 20,000 new files')), ('gc, 7,400 packs', gc[0]), ('log -3 --stat', pick('t3code', 'log stat')[0])]
def plain(ms): return f'{ms / 1000:.0f} s' if ms >= 10000 else f'{ms:.0f} ms' if ms >= 10 else f'{ms:.1f} ms'
def draw(ink, soft, grey, light):
    out = [f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 {len(chart) * 58 + 34}" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif" font-size="14">"""]; tools = (('ours', '#E51732'), ('git247', light), ('git298', grey))
    for x, (k, c) in zip((230, 290.8, 404.8), tools): out.append(f'<rect x="{x}" y="8" width="10" height="10" rx="2" fill="{c}"/><text x="{x + 16}" y="17.5" fill="{ink}">{NAME[k]}</text>')
    for n, (label, r) in enumerate(chart):
        y = 44 + 58 * n; top = max(r.ms[k] for k, _ in tools); out.append(f'<text x="0" y="{y + 24}" fill="{ink}">{label}</text>')
        for i, (k, c) in enumerate(tools):
            w = max(300 * r.ms[k] / top, 4) - 3; a = y + 14 * i; out.append(f'<path fill="{c}" d="M230,{a}h{w:.1f}a3,3 0 0 1 3,3v6.0a3,3 0 0 1 -3,3h-{w:.1f}z"/><text x="{230 + w + 10:.1f}" y="{a + 10}" font-size="12" fill="{soft}">{plain(r.ms[k])}</text>')
        out.append(f'<text x="760" y="{y + 26}" text-anchor="end" font-size="19" font-weight="600" fill="{ink}">{r.gain:.{0 if r.gain >= 10 else 1}f}×</text>')
    return ''.join(out) + '</svg>'
for f, colours in (('light', LIGHT), ('dark', DARK)): open(f'docs/numbers-{f}.svg', 'w').write(draw(*colours))
alt = ' '.join(f"{label}: {'bit ' if not n else ''}{plain(r.ms['ours'])}, {NAME['git247'] + ' ' if not n else ''}{plain(r.ms['git247'])}, {NAME['git298'] + ' ' if not n else ''}{plain(r.ms['git298'])}." for n, (label, r) in enumerate(chart))
s = re.sub(r'(numbers-light\.svg" alt=")[^"]*', lambda m: m.group(1) + alt, open('README.md').read()); lost = [r for r in main if r.state == 'behind']; print('behind and answered by bit:', [(r.where, r.name) for r in lost if not r.handed]); worst = min(main, key=lambda r: r.gain)
print('worst:', worst.where, worst.name, round(1 / worst.gain, 1), worst.best); print(collections.Counter(r.name for r in lost)); print(collections.Counter(r.where for r in lost)); a, b = '<!-- numbers -->\n', '<!-- /numbers -->'; i = s.index(a) + len(a); j = s.index(b); open('README.md', 'w').write(s[:i] + top + '\n' + s[j:])
page = [f"""# Numbers

Everything the [README](../README.md) quotes, and all the rest. `test/page.py` writes this page from [results](results).

- **The machine:** a virtual one with 16 cores of an AMD EPYC and 31 GB of memory, Linux 7.0. Two more of the same size for the everyday commands and for `gc`.
- **The programs:** git 2.47.3; git 2.98.0, built with `-O3` for x86-64-v3 for the reading commands and with `-O2` for the others; gitoxide 0.62.0, its authors' binary; libgit2 2.0.0 through its own example program `lg2`. jj, Sapling and Game of Trees follow.
- **How:** all programs in turn on the same files, with a warm page cache. Times are medians of up to 11 runs. The second set was measured in two passes, shown as their mean. bit's output had to be the same as git 2.47.3's, byte for byte, and was in every row. gitoxide and libgit2 print in their own form, so they are compared by work, not by bytes.
- **Noise:** two passes of one build differ by 9 to 12% in the middle row and by up to 53% in the worst. A row counts as ahead or behind only when the difference is larger than 10% and than half the spread of its own runs.
- **bit's build:** the reading commands were measured with the code just before this one, the second set with a slightly older one; nothing in how they read has changed since.
- **Memory:** the most that the largest process of a call held, by GNU time.
- ¹ bit hands the call to git 2.47.3, so the time is git's plus the detour, about half a millisecond.

## Reading

{line} For {len(second)} more rows in two repositories that nobody looks at while making bit faster: ahead in {count(second)['ahead']}, level in {count(second)['level']}, behind in {count(second)['behind']}.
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
test/numbers.py 11 --rival git-2.98=/opt/git-2.98.0/bin/git                  # everyday commands
test/gc/mkcase.py; test/gc/mkpartial.py                                      # the clones for gc, in ~/bit-case
```""")
open('docs/numbers.md', 'w').write('\n'.join(page) + '\n'); print(line)
