<picture>
  <source media="(prefers-color-scheme: dark)" srcset="logo/wordmark-dark.svg">
  <img src="logo/wordmark-light.svg" alt="bit" height="56">
</picture>

`git` for Linux, written in [Blood](https://blood-lang.org): the everyday commands with the output, files and exit codes of git 2.47.3. Everything else, the network included, goes to the git that is already there.

Early work, with a known fault: **don't run `gc` with it.** Where a stash was made by a tool that writes no message, `gc` loses the stashes older than 90 days. Set `gc.auto` to 0 until it is fixed.

## How much faster

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/numbers-dark.svg">
  <img src="docs/numbers-light.svg" alt="git grep -n WORD, 10,000 files: bit 20 ms, git 2.47 46 ms. git status, 10,000 files: bit 8.2 ms, git 2.47 12 ms. git ls-files, 10,000 files: bit 1.8 ms, git 2.47 2.5 ms. git show HEAD:FILE: bit 0.9 ms, git 2.47 1.2 ms. git diff --stat HEAD~20 HEAD: git 2.47 2.8 ms, bit 3.9 ms. git grep -n WORD HEAD: git 2.47 67 ms, bit 176 ms." width="760">
</picture>

Faster than git 2.47.3 in 25 of 28 native read commands (within 10% in 1, behind in 2: `diff --stat HEAD~20 HEAD` and `grep -n WORD HEAD`), measured at `a688328` on a 10,000-file repository with byte-for-byte output parity and no fallback to git. [All numbers and historical multi-rival results](docs/numbers.md)

## Build

```sh
./build.sh               # needs Blood 0.0.22, clang 16 or newer, lld and musl; makes dist/git
```

Keep the original git installed.

[In detail](docs/guide.md)

## License

[GPL-2.0-only](LICENSE), as git: parts of bit were written after its source. [ORIGINS.md](ORIGINS.md) says which, and [THIRD-PARTY.md](THIRD-PARTY.md) names everybody else's work.
