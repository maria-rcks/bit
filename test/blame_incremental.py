"""Compare complete incremental records in discovery order, with no fallback."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

bit = Path(sys.argv[1]).resolve()
git = os.environ.get("GIT", "/opt/git-2.47.3/bin/git")
stub = Path(__file__).resolve().with_name("exit97")

with tempfile.TemporaryDirectory() as d:
    env = dict(PATH="/usr/bin:/bin", HOME=d, GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="A", GIT_AUTHOR_EMAIL="a@example.org",
               GIT_COMMITTER_NAME="B", GIT_COMMITTER_EMAIL="b@example.org",
               GIT_AUTHOR_DATE="1700000000 -0330", GIT_COMMITTER_DATE="1700000100 +0530")

    def run(program, *args):
        return subprocess.check_output([program, *args], cwd=d, env=env)

    run(git, "init", "-q")
    old = Path(d, "old name")
    old.write_text("".join(f"line {i}\n" for i in range(50)))
    run(git, "add", ".")
    run(git, "commit", "-qm", "root")
    new = Path(d, "new name")
    old.rename(new)
    new.write_text(new.read_text().replace("line 4\n", "edit\n").replace("line 19\n", "extra\nline 19\n"))
    run(git, "add", "-A")
    run(git, "commit", "-qm", "rename and edit")
    for packed in (False, True):
        if packed:
            run(git, "gc", "--quiet")
        for flags in ([], ["--root"], ["-L", "3,25"]):
            args = ["blame", "--incremental", *flags, "HEAD", "--", new.name]
            expected = run(git, *args)
            actual = subprocess.check_output([bit, *args], cwd=d, env={**env, "BLOOD_GIT_ORIGINAL": stub})
            assert actual == expected, (args, packed, actual, expected)
