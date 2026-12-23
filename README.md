<picture>
  <source media="(prefers-color-scheme: dark)" srcset="logo/wordmark-dark.svg">
  <img src="logo/wordmark-light.svg" alt="bit" height="56">
</picture>

`git` for Linux, written in [Blood](https://blood-lang.org). It answers the everyday commands itself, with the output, files and exit codes of git 2.47.3, and hands everything else to the git that is already there.

## How much faster

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/numbers-dark.svg">
  <img src="docs/numbers-light.svg" alt="git status, 41,216 files: bit 30 ms, git 2.47 66 ms, git 2.98 78 ms, gitoxide 79 ms, libgit2 209 ms. git show HEAD:FILE: bit 0.7 ms, git 2.98 1.1 ms, git 2.47 1.1 ms, gitoxide 3.0 ms. git grep, 41,216 files: bit 73 ms, git 2.98 316 ms, git 2.47 339 ms. git add, 20,000 new files: bit 166 ms, git 2.47 789 ms, git 2.98 867 ms. git gc, 7,400 packs: bit 15.4 s, git 2.98 225 s, git 2.47 306 s. git log -3 --stat: git 2.98 6.3 ms, git 2.47 6.9 ms, bit 8.4 ms." width="760">
</picture>

Fastest in 66 of 160 tests, tied in 58, behind in 36. Behind is mostly where git still does the work, as in `log --stat`.

[All tests](docs/numbers.md)

## Build

You need Linux on x86-64, [Blood](https://blood-lang.org) 0.0.19, clang 16 or newer, lld and musl.

```sh
./build.sh               # dist/git, with what a second tester has passed
./build.sh OUT read      # only commands that read
./build.sh OUT all       # everything, also commands that write and that only their author has tested
```

Keep the original git installed. bit looks for it in `/usr/bin` and a few other usual folders, or at the absolute path in `BLOOD_GIT_ORIGINAL`. With `BLOOD_TOOLS_OFF=1` every call goes to the original.

## What it does itself

Before it writes or prints anything, bit decides whether it covers a call. If not, the process becomes the original, with the same arguments.

- **Reading:** common forms of `status`, `diff`, `log`, `show`, `grep`, `rev-parse`, `rev-list`, `merge-base`, `ls-files`, `ls-tree`, `cat-file`, `for-each-ref`, `config --get`, `remote -v` and `branch --show-current`
- **Writing:** `add`, `read-tree`, `write-tree`, `commit-tree` and `hash-object`. Built with `all` also `init`, `commit`, `checkout`, `switch`, `restore`, `reset`, `worktree add` and `update-ref`
- **Clean-up:** `gc` and `maintenance run`, also for partial clones and many worktrees

## What still goes to git

- everything that uses the network: `clone`, `fetch`, `pull`, `push`, `ls-remote`
- `merge`, `rebase`, `cherry-pick`, `revert`, `stash`, `tag`, `apply`, `bisect`, and `branch` for anything but the current name
- `blame`, `describe`, `reflog`, `shortlog`, `log --graph`, and searches through a whole history
- hooks, editors, signing, filters, submodules, sparse checkouts, shallow clones in `gc`, SHA-256 and reftable
- rare options of the commands above, and forms where git is still faster

[docs/design.md](docs/design.md) has the full list. It also says where bit is more careful than git: its `gc` stops when a ref, a reflog or an index is damaged, where git often goes on and deletes the work that hung on it.

## How far to trust it

This is early work. A second tester, who tried to break it, has passed the reading commands, `gc`, `add`, `read-tree`, `write-tree`, `commit-tree` and `hash-object`, in a state shortly before this one. `init`, `commit`, `checkout`, `switch`, `restore`, `reset`, `worktree add` and `update-ref` have only their author's tests behind them. The normal build leaves them to git. No test has found lost work since the last fixes, but keep a second copy of anything that matters.

## Tests

git's own suite, with bit in place of git: of 30,630 tests in 1,007 scripts, 30,626 pass. The 4 others (t5540, t5550) fail with git itself on that machine.

The other tests compare bit with git on random repositories, kill it at every system call, run both side by side, and damage files in many ways: [test/README.md](test/README.md).

## License

[GPL-2.0-only](LICENSE), as git: parts of bit were written after its source. [ORIGINS.md](ORIGINS.md) says which, and [THIRD-PARTY.md](THIRD-PARTY.md) names everybody else's work.
