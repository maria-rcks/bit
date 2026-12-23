"""table.py RESULTS.jsonl [COMMIT]: climb.py's results as a Markdown table, and how far two runs of the same build are apart.
A row's noise is the larger of 3% and the difference between its first two warm runs. Numbers are times faster than the best opponent."""
import collections, json, statistics, sys
rows = [json.loads(l) for l in open(sys.argv[1])]
if len(sys.argv) > 2: rows = [r for r in rows if r["commit"].startswith(sys.argv[2])]
ORDER = []; got = collections.defaultdict(list)
for r in rows:
    k = (r["set"], r["cold"], r["shape"], r["row"]); got[k].append(r)
    if r["row"] not in ORDER: ORDER.append(r["row"])
def noise(l): return max(.03, abs(l[0]["ms"]["ours"] - l[1]["ms"]["ours"]) / max(l[0]["ms"]["ours"], l[1]["ms"]["ours"])) if len(l) > 1 else .10
count = collections.Counter(); spread = []
for title, sel in (("warm", ("main", False)), ("cold", ("main", True)), ("second set, warm", ("second", False))):
    shapes = []; [shapes.append(k[2]) for k in got if k[:2] == sel and k[2] not in shapes]
    if not shapes: continue
    names = [n for n in ORDER if any((*sel, s, n) in got for s in shapes)]
    print(f"\n**{title}**\n\n| | " + " | ".join(names) + " |\n|---|" + "---|" * len(names))
    for s in shapes:
        cells = []
        for n in names:
            l = got.get((*sel, s, n))
            if not l: cells.append(""); continue
            g = statistics.mean(r["gain"] for r in l); e = noise(l); st = "lost" if g < 1 - e else "won" if g > 1 + e else "even"; count[title, st] += 1
            if len(l) > 1: spread.append(e)
            cells.append(f"{'**' if st == 'lost' else ''}{g:.2f}{'**' if st == 'lost' else ''}{'·' if l[-1]['handed'] else ''}")
        print(f"| {s} | " + " | ".join(cells) + " |")
print("\nBold is lost. A dot: git 2.47.3 gives the answer. " + "; ".join(f"{t}: " + ", ".join(f"{count[t, s]} {s}" for s in ("won", "even", "lost")) for t in dict.fromkeys(k[0] for k in count)) + ".")
if spread: q = sorted(spread); print(f"Noise between two runs of one build: median {100 * q[len(q) // 2]:.0f}%, nine in ten below {100 * q[len(q) * 9 // 10]:.0f}%, worst {100 * q[-1]:.0f}%.")
bad = [k for k, l in got.items() if any(not r["same"] for r in l)]; print("Answers that differ from git 2.47.3:", bad or "none")
