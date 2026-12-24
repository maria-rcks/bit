<picture>
  <source media="(prefers-color-scheme: dark)" srcset="logo/wordmark-dark.svg">
  <img src="logo/wordmark-light.svg" alt="bit" height="56">
</picture>

`git` for Linux, written in [Blood](https://blood-lang.org): the everyday commands with the output, files and exit codes of git 2.47.3. Everything else, the network included, goes to the git that is already there.

Early work, with a known fault: **don't run `gc` with it.** Where a stash was made by a tool that writes no message, `gc` loses the stashes older than 90 days. Set `gc.auto` to 0 until it is fixed.

## How much faster

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/numbers-dark.svg">
  <img src="docs/numbers-light.svg" alt="git status, 41,216 files: bit 32 ms, jj 50 ms, git 2.47 70 ms, git 2.98 71 ms, gitoxide 79 ms, libgit2 215 ms. git show HEAD:FILE: bit 0.8 ms, git 2.98 1.4 ms, git 2.47 1.7 ms, gitoxide 3.7 ms, jj 13 ms, Game of Trees 23 ms. git grep, 41,216 files: bit 91 ms, git 2.98 313 ms, git 2.47 316 ms. git add, 20,000 new files: bit 166 ms, git 2.47 789 ms, git 2.98 867 ms. git gc, 7,400 packs: bit 15 s, git 2.98 225 s, git 2.47 306 s. git log -3 --stat: git 2.98 6.9 ms, git 2.47 7.4 ms, bit 7.9 ms." width="760">
</picture>

Fastest in 73 of 160 tests, tied in 58, behind in 29. Behind is mostly where git still does the work, as in `log --stat`. [All numbers](docs/numbers.md)

## Build

```sh
./build.sh               # needs Blood 0.0.22, clang 16 or newer, lld and musl; makes dist/git
```

Keep the original git installed.

[In detail](docs/guide.md)

## License

[GPL-2.0-only](LICENSE), as git: parts of bit were written after its source. [ORIGINS.md](ORIGINS.md) says which, and [THIRD-PARTY.md](THIRD-PARTY.md) names everybody else's work.
