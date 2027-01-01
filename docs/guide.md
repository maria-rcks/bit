# bit in detail

`git` for Linux, written in [Blood](https://blood-lang.org). It answers the everyday commands itself, with the output, files and exit codes of git 2.47.3, and hands everything else to the git that is already there.

## How much faster

Fastest in 73 of 160 tests, tied in 58, behind in 29. Behind is mostly where git still does the work, as in `log --stat`. Measured at commit 5ab98c4, `add` and `gc` on earlier builds of the same day.

[All tests](numbers.md)

## Build

You need Linux on x86-64, [Blood](https://blood-lang.org) 0.0.30, clang 16 or newer, lld and musl.

```sh
./build.sh               # dist/git
./build.sh OUT https     # and git-bit-https beside OUT, which every command that talks to a server over HTTP needs
```

`git-bit-https` has AWS-LC inside. The first build with it fetches and compiles that library, for which it needs cmake, ninja and the headers of a C++ library.

bit looks for the original git in the usual folders and on `PATH`, or at the absolute path in `BLOOD_GIT_ORIGINAL`. With `BLOOD_TOOLS_OFF=1` every call goes to the original.

## What it does itself

Before it writes or prints anything, bit decides whether it covers a call. If not, the process becomes the original, with the same arguments.

- **Reading:** `status`, `diff`, `log`, `show`, `grep`, `blame`, `rev-parse`, `rev-list`, `merge-base`, `shortlog`, `describe`, `name-rev`, `ls-files`, `ls-tree`, `cat-file`, `diff-tree`, `diff-index`, `diff-files`, `for-each-ref`, `show-ref`, `range-diff`, `format-patch`, `fsck`, `config --get`, `remote -v`, and lists of branches and tags
- **Writing:** `add`, `commit`, `switch`, `checkout`, `merge`, `rebase`, `cherry-pick`, `revert`, `stash`, `restore`, `reset`, `branch NAME`, `tag NAME`, `apply`, `am`, `init`, `worktree add`, `update-ref`, `update-index`, `merge-tree`, `archive`, `bundle`, `sparse-checkout`, `read-tree`, `write-tree`, `commit-tree` and `hash-object`
- **Servers:** `clone`, `fetch`, `pull`, `push` and `ls-remote`, over HTTP with or without a login, through `ssh`, and with folders
- **Clean-up:** `gc` and `maintenance run`, also for partial clones and many worktrees

## What still goes to git

- proxies, `git://` and signed pushes
- `rebase -r`
- SHA-256 and reftable
- merge drivers of your own, and `textconv` in diffs
- rare options of the commands above

On a machine without another git such a call fails and says that the original git was not found.

[docs/design.md](design.md) has the full list. It also says where bit is more careful than git: its `gc` stops when a ref, a reflog or an index is damaged, where git often goes on and deletes the work that hung on it.

## How far to trust it

This is early work. A second tester, who tried to break it, has passed `gc`, the writing commands but `reset`, and the reading commands as they were in December 2026. What came later has its author's comparisons with git behind it. On 1 January 2027 a run of git's own suite still found four ways to lose work, which are fixed: `checkout NAME` where a file and a branch of a remote have that name, two actions in one `branch` call, a push with `push.useForceIfIncludes`, and the deletion of the folder a shell stands in. There may be more, so keep a second copy of anything that matters.

## Tests

git's own suite, run against `0545dc8` on 1 January 2027: bit alone, with no git to hand over to, passes 15,505 of 30,915 tests. Another 10,751 pass when the original git is there to take over what bit can't do. About 3,500 fail.

Until that day this page said that 30,626 of 30,630 pass. That was wrong: the way the suite was started made bit hand most of its calls to the original, so git was tested in large part.

The other tests compare bit with git on random repositories, kill it at every system call, run both side by side, and damage files in many ways: [test/README.md](../test/README.md).
