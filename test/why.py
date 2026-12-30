"""why.py OUT: builds a copy of git/ that prints FILE:LINE on stderr wherever it hands a call over."""
import os, re, shutil, subprocess, sys, tempfile
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); d = tempfile.mkdtemp(prefix="why.") + "/git"
shutil.copytree(here, d, ignore=shutil.ignore_patterns(".blood", ".git", "test", "docs", "dist"))
for root, _, files in os.walk(d):
    for f in files:
        if not f.endswith(".blood") or f == "package.blood": continue
        p = os.path.join(root, f); name = os.path.relpath(p, d)[:-6]
        lines = [re.sub(r"fail (lib\.)?Pass \{\}", lambda m: '{ let _ = dbg("%s:%d"); %s }' % (name, n, m.group(0)), l) for n, l in enumerate(open(p), 1)]
        open(p, "w").writelines(lines)
subprocess.run(["blood", "pkg", "fetch"], cwd=d, capture_output=True)
r = subprocess.run(["blood", "build", "--dev", "-o", os.path.abspath(sys.argv[1])], cwd=d, capture_output=True, text=True)
print((r.stdout + r.stderr)[-1500:]); shutil.rmtree(os.path.dirname(d))
