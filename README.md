<picture>
  <source media="(prefers-color-scheme: dark)" srcset="logo/wordmark-dark.svg">
  <img src="logo/wordmark-light.svg" alt="bit" height="56">
</picture>

`git` for Linux, written in [Blood](https://blood-lang.org). It answers the everyday commands itself, with the output, files and exit codes of git 2.47.3, and hands everything else to the git that is already there.

## How much faster

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/numbers-dark.svg">
  <img src="docs/numbers-light.svg" alt="status in 41,216 files: bit 28 ms, git 2.47.3 62, git 2.98.0 65. log --oneline -20: 1.0, 2.0, 2.3. grep -n in 41,216 files: 93, 344, 315. add -A with 20,000 new files: 166, 789, 867. gc with 7,400 packs: 15 s, 306, 225. log -3 --stat: 6.7 ms, 6.4, 5.7." width="760">
</picture>

<!-- numbers -->
Fastest of all in 70 of 150 rows, level in 53, behind in 27. Those are 15 reading commands in five repositories, each as cloned and once with all of git's own caches on, against git 2.47.3, git 2.98.0, gitoxide and libgit2. In 75 of these rows bit doesn't know the case yet and the original git answers after a short detour. jj, Sapling and Game of Trees follow.

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | Memory: bit, git 2.98.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---:|---|
| `status --short` | **28.0 ms** | 61.9 ms | 65.0 ms | 71.2 ms | 212 ms | – | 2.2x faster |
| `diff` | **9.4 ms** | 11.7 ms | 11.6 ms | – | 160 ms | – | 1.2x faster |
| `log --oneline -20` | **1.0 ms** | 2.0 ms | 2.3 ms | – | 233 ms | – | 2.1x faster |
| `show HEAD` | **2.9 ms** | 4.3 ms | 3.7 ms | – | – | – | 1.2x faster |
| `show HEAD:FILE` | **0.8 ms** | 1.9 ms | 1.2 ms | 3.5 ms | – | – | 1.7x faster |
| `grep -n WORD` | **92.7 ms** | 344 ms | 315 ms | – | – | – | 3.4x faster |
| `log -3 --stat` ¹ | 6.7 ms | 6.4 ms | **5.7 ms** | – | – | – | 1.2x slower, git 2.98.0 |
| `blame FILE` ¹ | 320 ms | **321 ms** | 325 ms | 459 ms | 8.00 s | – | level |
| `add -A`, 20,000 new files | **166 ms** | 789 ms | 867 ms | – | – | 17 MB, 10 MB | 4.8x faster |
| `commit -am`, one file | **9.5 ms** | 11.8 ms | 11.4 ms | – | – | 9 MB, 10 MB | 1.2x faster |
| `switch`, 4,000 files differ | **38.3 ms** | 118 ms | 126 ms | – | – | 25 MB, 28 MB | 3.1x faster |
| `reset --hard`, one file | **15.8 ms** | 36.5 ms | 37.6 ms | – | – | 10 MB, 12 MB | 2.3x faster |
| `gc`, 7,400 packs | **15 s** | 306 s | 225 s | – | – | 2.6 GB, 2.0 GB | 14.6x faster |
| `gc`, 7,400 packs, partial clone | **17 s** | 319 s | 424 s | – | – | 1.2 GB, 697 MB | 18.3x faster |

The first eight rows ran in a clone of [t3code](https://github.com/pingdotgg/t3code) with 41,216 files, the next four in a made-up project of 20,000 files. The `gc` rows are a clone with 7,400 packs, 143,000 loose objects and 216 worktrees, once whole and once partial. `commit`, `switch` and `reset` need a build with `all`. ¹ Answered by git.

Size of the main program: bit 3.8 MB, git 2.47.3 4.4 MB, git 2.98.0 5.3 MB, gitoxide 0.62.0 27.6 MB, libgit2 2.0.0 2.2 MB. git's needs shared libraries and helpers beside it, and bit needs git for what it hands over.
<!-- /numbers -->

Behind are mostly repositories that have all of git's caches on, and `log --stat`, `log -- FOLDER` and diffs between commits elsewhere. The worst is `diff` in Linux with those caches: git 2.98.0 needs less than half the time. In every one of these rows bit still hands the call to git 2.47.3. Answering them itself, and faster, is what is being worked on. One everyday row is lost by bit's own answer: `diff HEAD~50 HEAD` in the made-up project takes it 5.1 ms, and git 2.98.0 4.3 ms.

[All rows, the machine and how to repeat it](docs/numbers.md).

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
