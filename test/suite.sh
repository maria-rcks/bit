#!/bin/bash
# suite.sh [JOBS] [GLOB...]: git's own tests against bit, which sees no other git. Runs them with git too, and prints how
# many pass with bit alone, how many only with git's help, and how many fail. Needs sudo, gcc and python3.
#
# A call that bit can't do ends with 127 and a message. A small program between the suite and bit notes it and lets git
# do that call, so that later tests find what they need. It carries the mark of our tools, so bit doesn't take it for a git.
# Such a test counts as "git helped", never as bit's.
#
# The suite sets variables of its own in every test. bit asks git when it meets one it doesn't know, so they are kept away
# from it, and the defaults they stand for are given in ways people use.
set -u
here=$(cd "$(dirname "$0")" && pwd); BIT=$(realpath "${BIT:-$here/../dist/git}"); j=${1:-$(nproc)}; shift; [ $# -gt 0 ] || set -- 't[0-9]*.sh'
real=/opt/git-2.47.3; src=~/src/git-2.47.3; [ -x "$BIT" ] && [ -x $real/bin/git ] && [ -d $src/t ] || { echo "suite.sh: needs bit, $real and $src (test/setup.sh makes the last two)" >&2; exit 1; }
# Where bit would look for a git there must be none, for this run only. bit takes nothing but an ordinary file for one.
folders='/usr/bin /bin /usr/sbin /sbin /usr/local/sbin /usr/local/bin /run/wrappers/bin /run/current-system/sw/bin /nix/var/nix/profiles/default/bin /opt/homebrew/bin'
if [ -z "${SUITE_HIDDEN-}" ]; then
  exec sudo --preserve-env=PATH,HOME unshare -m --propagation private bash -c 'for f in $1; do [ ! -f $f/git ] || mount --bind /dev/null "$(realpath $f/git)" || exit 1; done; u=$2; shift 2; exec setpriv --reuid "$u" --regid "$(id -g "$u")" --init-groups env "$@"' _ "$folders" "$(id -un)" SUITE_HIDDEN=1 "BIT=$BIT" "USER=$(id -un)" "LOGNAME=$(id -un)" bash "$here/suite.sh" "$j" "$@"
fi
o=$(mktemp -d); export o real; mkdir "$o/bit" "$o/bin" "$o/exec" "$o/tmp"
cp "$BIT" "$o/bit/git"; for h in "$(dirname "$BIT")"/git-bit-https; do [ ! -f "$h" ] || cp "$h" "$o/bit/"; done
for f in $folders; do [ ! -f $f/git ] || { echo "suite.sh: $f/git is still there" >&2; exit 1; }; done

cat > "$o/between.c" <<'C'
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>
__asm__(".section .note.mark,\"a\",@note\n.long 4,11,1\n.ascii \"Mix\\0\"\n.ascii \"blood-tool\\0\\0\"\n.previous\n");
static const char MISSING[] = "fatal: the original git was not found; set BLOOD_GIT_ORIGINAL to its absolute path\n";
static pid_t child;
static void pass_on(int s) { if (child > 0) kill(child, s); }
static int is(const char *name, const char *value) { const char *v = getenv(name); return v && !strcmp(v, value); }
int main(int n, char **a) {
  const int signals[] = {SIGTERM, SIGINT, SIGHUP, SIGUSR1, SIGALRM};
  const char *base = strrchr(a[0], '/'); base = base ? base + 1 : a[0];
  int fresh = 0, other = 0, daemon = n > 1 && !strcmp(a[1], "daemon");
  for (int i = 1; i < n; i++) {
    if (!strcmp(a[i], "init") || !strcmp(a[i], "init-db") || !strcmp(a[i], "clone")) fresh = 1;
    const char *more[] = {"submodule", "--recurse-submodules", "worktree", "pull", "fetch", "push"};
    for (int k = 0; k < 6; k++) if (!strcmp(a[i], more[k])) other = 1;
  }
  char **v = calloc(n + 5, sizeof *v), *branch = getenv("GIT_TEST_DEFAULT_INITIAL_BRANCH_NAME"); int k = 0, skip = 0; v[k++] = "git";
  if (fresh && branch) { v[k++] = "-c"; if (asprintf(&v[k++], "init.defaultBranch=%s", branch) < 0) return 126; skip = 2; }
  if (!strncmp(base, "git-", 4)) v[k++] = (char *)base + 4;
  for (int i = 1; i < n; i++) v[k++] = a[i];
  struct stat s; off_t at = !fstat(0, &s) && S_ISREG(s.st_mode) ? lseek(0, 0, SEEK_CUR) : -1;
  off_t before = !fstat(2, &s) && S_ISREG(s.st_mode) ? s.st_size : -1;
  if (!(child = fork())) {
    if (daemon) _exit(127); /* the suite reads a daemon's first line, and that mustn't be bit's message */
    if (is("GIT_MERGE_VERBOSITY", "5")) unsetenv("GIT_MERGE_VERBOSITY");
    if (fresh || other) {
      if (is("GIT_DEFAULT_HASH", "sha1")) unsetenv("GIT_DEFAULT_HASH");
      if (is("GIT_DEFAULT_REF_FORMAT", "files")) unsetenv("GIT_DEFAULT_REF_FORMAT");
      unsetenv("GIT_CEILING_DIRECTORIES"); unsetenv("GIT_TEST_DEFAULT_INITIAL_BRANCH_NAME");
    }
    execv(BIT, v); _exit(126);
  }
  for (int i = 0; i < 5; i++) { struct sigaction old; sigaction(signals[i], 0, &old); if (old.sa_handler != SIG_IGN) signal(signals[i], pass_on); }
  int st; while (waitpid(child, &st, 0) < 0 && errno == EINTR);
  if (WIFSIGNALED(st)) { signal(WTERMSIG(st), SIG_DFL); kill(getpid(), WTERMSIG(st)); pause(); }
  if (WEXITSTATUS(st) != 127) return WEXITSTATUS(st);
  if (!daemon && !fstat(2, &s) && S_ISREG(s.st_mode)) { /* without bit's message, 127 was somebody else's */
    ssize_t m = sizeof MISSING - 1; int fd = open("/proc/self/fd/2", O_RDWR); off_t e = fd < 0 ? -1 : lseek(fd, 0, SEEK_END), from = before < 0 || before > e ? 0 : before;
    if (fd < 0) return 127;
    if (e - from > 1 << 20) from = e - (1 << 20);
    size_t size = e > from ? (size_t)(e - from) : 0; char *t = malloc(size + 1); ssize_t got = pread(fd, t, size, from); char *found = got < m ? 0 : memmem(t, got, MISSING, m);
    if (!found) return 127;
    /* It goes away again, unless another call in the same pipeline has written behind it. */
    if (found + m == t + got && lseek(fd, 0, SEEK_END) == e) { if (ftruncate(fd, e - m)) return 126; if (!(fcntl(2, F_GETFL) & O_APPEND)) lseek(2, e - m, SEEK_SET); }
    close(fd);
  }
  if (at >= 0) lseek(0, at, SEEK_SET);
  char *log = getenv("SUITE_LOG"), *now = getenv("SUITE_TEST"), line[300]; int fd = log ? open(log, O_WRONLY | O_APPEND | O_CREAT, 0666) : -1;
  if (fd >= 0) { int l = snprintf(line, sizeof line, "%s\t%.100s %.100s\n", now ? now : "0", n > 1 ? a[1] : "", n > 2 ? a[2] : ""); if (write(fd, line, l) < 0) return 126; close(fd); }
  for (int i = 0; i < 5; i++) signal(signals[i], SIG_DFL);
  v[skip] = "git"; execv(GIT, v + skip); return 126;
}
C
gcc -O1 -DBIT="\"$o/bit/git\"" -DGIT="\"$real/bin/git\"" -o "$o/bin/git" "$o/between.c" && head -c 1024 "$o/bin/git" | grep -qa blood-tool || { echo "suite.sh: the program in between wasn't built as it must be" >&2; exit 1; }
for f in $real/libexec/git-core/*; do ln -s "$f" "$o/exec/"; done
for n in git git-upload-pack git-receive-pack; do ln -sf "$o/bin/git" "$o/exec/$n"; [ $n = git ] || ln -s git "$o/bin/$n"; done
for n in git-shell git-upload-archive git-cvsserver scalar; do [ ! -e $real/bin/$n ] || ln -s $real/bin/$n "$o/bin/$n"; done

# Two copies of the suite: one tells which test is running and finds its helpers beside the program in between.
for w in git bit; do
  mkdir "$o/$w-run"; cp -a $src "$o/$w-tree"; e=$real/libexec/git-core; [ $w = git ] || e=$o/exec
  # A variable for this folder would be one that bit doesn't know.
  sed -i "s#\${GIT_TEST_EXEC_PATH:-[^}]*}#$e#; /^[[:space:]]*test_count=.*+ *1))\$/s/\$/; SUITE_TEST=\$test_count; export SUITE_TEST/" "$o/$w-tree/t/test-lib.sh"
  grep -q "GIT_EXEC_PATH=$e" "$o/$w-tree/t/test-lib.sh" && grep -q 'export SUITE_TEST' "$o/$w-tree/t/test-lib.sh" || { echo "suite.sh: the suite isn't the one this was written for" >&2; exit 1; }
done
unset GIT_TEST_EXEC_PATH BLOOD_GIT_ORIGINAL BLOOD_GIT_SLOW BLOOD_TOOLS_OFF; export TEST_NO_MALLOC_CHECK=1
for w in bit git; do
  export w GIT_TEST_INSTALLED=$o/bin; [ $w = bit ] || GIT_TEST_INSTALLED=$real/bin
  (cd "$o/$w-tree/t" && ls $@ | xargs -P "$j" -I{} bash -c 'b=${1%.sh}; [ $w = git ] || export SUITE_LOG=$o/$w-run/$b.asked; timeout -k 5 300 bash "./$1" --root="$o/tmp/$w-$b" -v -x > "$o/$w-run/$b.tap" 2>&1 < /dev/null; rm -rf "$o/tmp/$w-$b"' _ {})
done

python3 - "$o" <<'P'
import collections, glob, os, re, sys
o = sys.argv[1]
help_ = re.compile(r"original git was not found|needs the original git|isn't supported yet|is not a git command"); trace = re.compile(r'GIT_TRACE|trace2|trace\.|\.perf', re.I)
def read(path):
    """The outcome of every test, and for what fails whether its output speaks of a missing git or of git's trace files."""
    found, why, text = {}, {}, []
    for line in open(path, errors='replace') if os.path.exists(path) else []:
        m = re.match(r'(not ok|ok) (\d+)(.*)', line)
        if not m: text = [line] if line.startswith('expecting success of') else text + [line]; continue
        n, said = int(m[2]), ''.join(text); text = []
        found[n] = 'skipped' if re.search('# skip', m[3], re.I) or '# TODO' in m[3] else m[1]
        why[n] = 'fails, git asked' if help_.search(said) else 'fails, needs a trace' if trace.search(said) else 'fails'
    return found, why
areas = [('basics, config, refs', 't0|t1'), ('index, checkout, restore, worktree, ls-files', 't2|t30|t31'), ('branch, notes', 't32|t33'), ('rebase, cherry-pick, revert', 't34|t35'), ('add, rm, mv', 't36|t37|t700[12]'), ('stash', 't390[3-9]'), ('other t3', 't3'), ('diff', 't40'), ('apply, am', 't41|t425'), ('log, rerere, mailmap', 't4'), ('packs, gc, prune, repack', 't53|t65|t77|t790'), ('fetch, push, clone, servers', 't5'), ('merge, rev-list, bisect, for-each-ref', 't6'), ('submodule', 't74'), ('tag, reset, clean, commit, status, merge', 't7[0-6]'), ('grep, blame, difftool', 't7|t8'), ('mail, svn, cvs, p4, fast-import, gitweb', 't9')]
kinds = ['bit alone', 'git helped', 'fails', 'fails, git asked', 'fails, needs a trace', 'git fails', 'not reached', 'skipped']
table, failed = collections.defaultdict(collections.Counter), []
for path in sorted(glob.glob(o + '/git-run/*.tap')):
    script = os.path.basename(path)[:-4]; (git, _), (bit, why), asked = read(path), read(f'{o}/bit-run/{script}.tap'), set()
    if os.path.exists(f'{o}/bit-run/{script}.asked'): asked = {int(l.split('\t')[0]) for l in open(f'{o}/bit-run/{script}.asked', errors='replace') if re.match(r'\d+\t', l)}
    area = next((a for a, r in areas if re.match(r, script)), 'other')
    for n, g in git.items():
        b = bit.get(n)
        kind = 'skipped' if 'skipped' in (g, b) else 'git fails' if g == 'not ok' else 'not reached' if b is None else ('bit alone' if b == 'ok' else why[n]) if n not in asked else 'git helped' if b == 'ok' else 'fails, git asked'
        table[area][kind] += 1
        if kind.startswith('fails') or kind == 'not reached': failed.append(f'{script} {n}\t{kind}\n')
print('| | ' + ' | '.join(kinds) + ' |\n|---' * 1 + '|---' * len(kinds) + '|')
for a, _ in areas + [('other', '')]:
    if table[a]: print('|', a, '|', ' | '.join(str(table[a][k]) for k in kinds), '|')
print('| all |', ' | '.join(str(sum(t[k] for t in table.values())) for k in kinds), '|')
open(o + '/failed.txt', 'w').writelines(failed); print(f'\n{sum(sum(t.values()) for t in table.values())} tests. What fails: {o}/failed.txt')
P
rm -rf "$o"/{git,bit}-tree "$o/tmp"
