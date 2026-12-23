"""Two programs taking turns, so that a busy machine slows both: medians in ms.
usage: ab.py REPO RUNS A B [--from INDEX] -- git arguments...    with --from, GIT_INDEX_FILE starts as a copy of INDEX"""
import os, shutil, statistics, subprocess, sys, time
i = sys.argv.index('--'); repo, runs, a, b = sys.argv[1:5]; more = sys.argv[5:i]; args = sys.argv[i + 1:]
env = {**os.environ, 'GIT_CONFIG_NOSYSTEM': '1', 'BLOOD_GIT_ORIGINAL': os.environ.get('BLOOD_GIT_ORIGINAL', '/opt/git-2.47.3/bin/git')}; took = {a: [], b: []}
if more: env['GIT_INDEX_FILE'] = f'/dev/shm/ab-{os.getpid()}'
for n in range(int(runs)):
    for exe in ((a, b) if n % 2 else (b, a)):
        if more: shutil.copy(more[1], env['GIT_INDEX_FILE'])
        t = time.perf_counter(); subprocess.run([exe, *args], cwd=repo, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); took[exe].append((time.perf_counter() - t) * 1000)
if more: os.unlink(env['GIT_INDEX_FILE'])
m = {k: statistics.median(v) for k, v in took.items()}; print(f'{" ".join(args)}: {m[a]:.2f} and {m[b]:.2f} ms, {m[a] / m[b]:.2f}x')
