<picture>
  <source media="(prefers-color-scheme: dark)" srcset="logo/wordmark-dark.svg">
  <img src="logo/wordmark-light.svg" alt="bit" height="56">
</picture>

`git` for Linux, written in [Blood](https://blood-lang.org). It answers the everyday commands itself, with the output, files and exit codes of git 2.47.3, and hands everything else to the git that is already there.

## How much faster

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/numbers-dark.svg">
  <img src="docs/numbers-light.svg" alt="git status, 41,216 files: bit 32 ms, jj 50 ms, git 2.47 70 ms, git 2.98 71 ms, gitoxide 79 ms, libgit2 215 ms. git show HEAD:FILE: bit 0.8 ms, git 2.98 1.4 ms, git 2.47 1.7 ms, gitoxide 3.7 ms, jj 13 ms, Game of Trees 23 ms. git grep, 41,216 files: bit 91 ms, git 2.98 313 ms, git 2.47 316 ms. git add, 20,000 new files: bit 166 ms, git 2.47 789 ms, git 2.98 867 ms. git gc, 7,400 packs: bit 15 s, git 2.98 225 s, git 2.47 306 s. git log -3 --stat: git 2.98 6.9 ms, git 2.47 7.4 ms, bit 7.9 ms." width="760">
</picture>

Fastest in 73 of 160 tests, tied in 58, behind in 29. Behind is mostly where git still does the work, as in `log --stat`. Measured at commit 5ab98c4, `add` and `gc` on earlier builds of the same day.

[All tests](docs/numbers.md)

## Build

You need Linux on x86-64, [Blood](https://blood-lang.org) 0.0.20, clang 16 or newer, lld and musl.

```sh
./build.sh               # dist/git, with what a second tester has passed
./build.sh OUT read      # only commands that read
./build.sh OUT all       # everything, also commands that write and that only their author has tested
```

Keep the original git installed. bit looks for it in `/usr/bin` and a few other usual folders, or at the absolute path in `BLOOD_GIT_ORIGINAL`. With `BLOOD_TOOLS_OFF=1` every call goes to the original.

## What it does itself

Before it writes or prints anything, bit decides whether it covers a call. If not, the process becomes the original, with the same arguments.

- **Reading:** common forms of `status`, `diff`, `log`, `show`, `grep`, `rev-parse`, `rev-list`, `merge-base`, `ls-files`, `ls-tree`, `cat-file`, `for-each-ref`, `config --get`, `remote -v` and `branch --show-current`
- **Writing:** `add`, `commit`, `switch`, `checkout`, `merge`, `stash`, `restore`, `branch NAME`, `tag NAME`, `apply`, `init`, `worktree add`, `update-ref`, `read-tree`, `write-tree`, `commit-tree` and `hash-object`. Built with `all` also `reset`
- **Clean-up:** `gc` and `maintenance run`, also for partial clones and many worktrees

## What still goes to git

- everything that uses the network: `clone`, `fetch`, `pull`, `push`, `ls-remote`
- `rebase`, `cherry-pick`, `revert`, `reset`, `bisect`, and lists of branches and tags
- `blame`, `describe`, `reflog`, `shortlog`, `log --graph`, and searches through a whole history
- hooks, editors, signing, filters, submodules, sparse checkouts, shallow clones in `gc`, SHA-256 and reftable
- rare options of the commands above, and forms where git is still faster

[docs/design.md](docs/design.md) has the full list. It also says where bit is more careful than git: its `gc` stops when a ref, a reflog or an index is damaged, where git often goes on and deletes the work that hung on it.

## How far to trust it

This is early work. A second tester, who tried to break it, has passed everything in the normal build: the reading commands, `gc`, and the writing commands above. `reset` has only its author's tests behind it, and the normal build leaves it to git. No test has found lost work since the last fixes, but keep a second copy of anything that matters.

## Tests

git's own suite, with bit in place of git: of 30,630 tests in 1,007 scripts, 30,626 pass. The 4 others (t5540, t5550) fail with git itself on that machine.

The other tests compare bit with git on random repositories, kill it at every system call, run both side by side, and damage files in many ways: [test/README.md](test/README.md).

## License

[GPL-2.0-only](LICENSE), as git: parts of bit were written after its source. [ORIGINS.md](ORIGINS.md) says which, and [THIRD-PARTY.md](THIRD-PARTY.md) names everybody else's work.
