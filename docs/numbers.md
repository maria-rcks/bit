# Numbers

Everything the [README](../README.md) quotes, followed by the earlier multi-rival measurements preserved below.

## Current native read commands (`a688328`)

Measured directly from `bit` built at commit `a688328` (`./build.sh dist/git`, 4.9 MB static x86-64 binary) against `git 2.47.3`.

- **The machine:** a virtual machine with 4 vCPUs of an AMD EPYC and Linux 7.0 (`x86_64`).
- **The repository:** a disposable synthetic repository with 10,000 tracked `.ts` files across 200 directories, 256 commits (packed with `git repack -adq` plus 5 loose commits on top, 4 tags, 2 branches, 1 remote), 1 staged edit, and 2 unstaged edits.
- **How:** 2 warm-up runs followed by 11 interleaved warm-cache runs per command (`git` and `bit` alternating order on each iteration), reporting medians.
- **Parity and no fallback:** every run checked byte-for-byte equality of exit code, `stdout`, and `stderr` against `git 2.47.3`, with `BLOOD_GIT_ORIGINAL=test/exit97` so any fallback to `git` immediately exits 97. All 28 rows below ran natively with 0 fallbacks and 0 mismatches. Two other tested commands (`log --oneline -20 -- FOLDER` and `log -3 --stat`) exited 97 and are excluded because `bit` hands them to `git`.
- **Summary (10% margin):** faster in 25 of 28 native read commands, level in 1 (`diff HEAD~3 HEAD`), and behind in 2 (`diff --stat HEAD~20 HEAD` at 1.4x slower and `grep -n useEffectEvent HEAD` at 2.6x slower).

| Command | bit (`a688328`) | git 2.47.3 | bit min..max | Output bytes | Against git 2.47.3 |
|---|---:|---:|---:|---:|---|
| `status --short` | **8.9 ms** | 11.5 ms | 5.71..12.48 ms | 87 | 1.3x faster |
| `status` | **8.2 ms** | 12.0 ms | 5.41..11.32 ms | 375 | 1.5x faster |
| `diff` | **5.6 ms** | 7.3 ms | 4.23..13.48 ms | 748 | 1.3x faster |
| `diff --cached` | **1.7 ms** | 2.4 ms | 1.45..3.54 ms | 365 | 1.4x faster |
| `diff HEAD~3 HEAD` | 1.4 ms | 1.6 ms | 1.14..1.70 ms | 1,102 | level (within 10%) |
| `diff --raw HEAD~3 HEAD` | **1.2 ms** | 1.4 ms | 1.06..2.00 ms | 177 | 1.2x faster |
| `diff --stat HEAD~20 HEAD` | 3.9 ms | **2.8 ms** | 3.20..7.56 ms | 1,226 | 1.4x slower |
| `diff --name-only HEAD~50..HEAD` | **2.6 ms** | 2.9 ms | 2.33..5.54 ms | 2,470 | 1.1x faster |
| `log --oneline -20` | **0.8 ms** | 1.3 ms | 0.67..1.27 ms | 655 | 1.5x faster |
| `log --oneline HEAD~200..HEAD` | **1.7 ms** | 2.3 ms | 1.56..2.11 ms | 6,911 | 1.3x faster |
| `log -5 --format=%h%x09%an%x09%s` | **0.8 ms** | 1.4 ms | 0.65..1.21 ms | 185 | 1.6x faster |
| `show HEAD` | **1.5 ms** | 1.8 ms | 1.26..3.24 ms | 515 | 1.2x faster |
| `show HEAD:FILE` | **0.9 ms** | 1.2 ms | 0.63..2.11 ms | 678 | 1.4x faster |
| `show --stat HEAD~10` | **1.4 ms** | 2.3 ms | 0.96..2.24 ms | 295 | 1.7x faster |
| `grep -n useEffectEvent` | **20.3 ms** | 46.2 ms | 11.53..24.62 ms | 11,001 | 2.3x faster |
| `grep -n useEffectEvent -- src/mod00` | **3.4 ms** | 7.2 ms | 2.24..6.46 ms | 559 | 2.1x faster |
| `grep -n useEffectEvent HEAD` | 176 ms | **66.8 ms** | 116.19..525.00 ms | 11,686 | 2.6x slower |
| `ls-files` | **1.8 ms** | 2.5 ms | 1.58..3.39 ms | 260,000 | 1.4x faster |
| `ls-tree -r --name-only HEAD` | **3.2 ms** | 4.2 ms | 2.71..4.73 ms | 260,000 | 1.3x faster |
| `rev-parse HEAD` | **0.6 ms** | 1.1 ms | 0.48..1.60 ms | 41 | 1.9x faster |
| `rev-parse --show-toplevel` | **0.5 ms** | 0.8 ms | 0.39..1.43 ms | 29 | 1.7x faster |
| `rev-list --count HEAD~200..HEAD` | **1.4 ms** | 1.8 ms | 1.32..2.76 ms | 4 | 1.3x faster |
| `merge-base HEAD HEAD~100` | **1.0 ms** | 1.8 ms | 0.88..1.27 ms | 41 | 1.8x faster |
| `branch --show-current` | **0.5 ms** | 0.8 ms | 0.40..0.70 ms | 5 | 1.7x faster |
| `remote -v` | **0.4 ms** | 0.7 ms | 0.34..0.63 ms | 107 | 1.7x faster |
| `for-each-ref` | **0.6 ms** | 0.9 ms | 0.41..1.02 ms | 398 | 1.5x faster |
| `cat-file -p HEAD` | **0.4 ms** | 0.8 ms | 0.38..0.57 ms | 226 | 1.8x faster |
| `config --get gc.auto` | **0.5 ms** | 0.7 ms | 0.32..0.60 ms | 2 | 1.6x faster |

---

## Packed grep with a per-worker cache

On a separate synthetic history, `grep -n useEffectEvent HEAD` ran **about 14 times faster** with the cache in both runs. The files share unusually long delta chains. Tracing the 9,995 packed blobs in `HEAD` through `git verify-pack -v` gives 191,446 visits to just 10,085 distinct entries when each file starts from scratch. Each worker now reuses its inflation tables and keeps recent objects in two 1 MiB buffers.

Medians in milliseconds on one Linux core, with Blood 0.0.22, clang 19 and the static `read` build of both versions. Each row used two warm-ups and 12 interleaved trials per executable, rotating through all six orders. Every timed call matched Git's exit code, stdout and stderr with `BLOOD_GIT_ORIGINAL=test/exit97`. The earlier four-core results above remain separate.

| Command | bit `46058ad` | bit with cache | Git 2.47.3 |
|---|---:|---:|---:|
| `grep -n useEffectEvent HEAD` | 798.51 | 56.26 | 193.13 |
| Same command, second run | 808.54 | 57.88 | 192.86 |
| `grep -n noSuchWord HEAD` | 830.72 | 57.03 | 213.44 |
| `grep -n useEffectEvent HEAD` after repacking without deltas | 478.44 | 44.83 | 188.78 |
| `grep -n useEffectEvent` | 78.22 | 75.45 | 207.78 |
| `status --short` | 38.43 | 39.27 | 40.17 |
| `status --porcelain -- src/mod000` | 4.90 | 4.70 | 7.86 |
| `diff --stat HEAD~20 HEAD` | 6.48 | 6.06 | 5.49 |
| Same diff, second run | 6.58 | 6.63 | 5.87 |

The repository had 200 directories with 50 TypeScript files each. Each file had an id, a revision and 24 scale functions shared within its directory. Every 53rd file included `useEffectEvent(onChange);` starting at file 0. After the initial commit, revision `v` updated file `37 * v % 10000` for `v` from 1 through 255. We ran `git repack -adqf --threads=1` after revision 250, then left one edit staged, two unstaged and one untracked file. The control used a copy of the same history repacked with `--window=0`.

## Reusing a packed base in a diff

For `diff --stat HEAD~20 HEAD`, Git stored the old blob as a delta against the new one in 15 of the 20 pairs in the 256-commit history above. The other five new blobs were loose. On a shorter history all 20 pairs shared a chain. Tracing the pairs with `git verify-pack -v` and `git cat-file --batch-check` gives 697 packed entries to decode separately versus 423 when keeping the other side during the walk, and 828 versus 424 on the shorter history. A trial with a general cache per batch increased the larger history's median from 6.45 to 7.52 ms, so we discarded it.

These are medians in milliseconds for the same command, with two warm-ups per executable followed by all six orders of the three executables in rotation. Each run checked the exit status and both output streams against Git with `BLOOD_GIT_ORIGINAL=test/exit97`. The last column counts individual trials in which the changed build beat the previous build.

| History | bit `e7a6bc8` | bit reusing the base | Git 2.47.3 | Faster trials |
|---|---:|---:|---:|---:|
| 256 commits | 6.47 | 6.02 | 5.96 | 34/36 |
| 256 commits, repeat | 6.17 | 5.80 | 5.41 | 41/48 |
| 256 commits, control run | 6.20 | 5.73 | 5.59 | 28/30 |
| 256 commits, last run | 6.50 | 6.38 | 6.16 | 17/24 |
| 32 commits | 4.85 | 4.17 | 4.04 | 31/36 |
| 32 commits, repeat | 4.48 | 3.74 | 3.70 | 48/48 |
| 32 commits, control run | 6.86 | 5.65 | 5.83 | 30/30 |
| 32 commits, last run | 7.10 | 6.11 | 6.19 | 24/24 |
| 256 commits, no deltas, repeat | 5.00 | 4.98 | 4.69 | 20/48 |
| 32 commits, no deltas, repeat | 3.18 | 3.19 | 3.80 | 24/48 |

The larger history used the packed grep setup above. The shorter one used 2,000 files in 40 directories, with edits at `37 * v % 2000` and all 32 commits packed. The controls used `git repack -adqf --window=0 --threads=1` before adding any loose commits. Both histories produced 633 bytes of diffstat output. Git still led on the larger history. The no-delta controls showed no repeatable gain.

On the larger history, `grep -n useEffectEvent HEAD` took 55.85 ms before and 56.01 ms after versus Git's 199.93 ms over 30 trials. In the same run `status --porcelain -- src/mod000` went from 5.25 to 5.41 ms versus Git's 8.28 ms. The median for `status --short` increased by about 2% in both longer control runs (38.12 to 38.92 ms and 41.44 to 42.27 ms, versus Git's 39.24 and 43.71 ms). In an earlier 12-trial sample it went from 41.81 to 45.18 ms versus Git's 43.28 ms.

Both builds used the static **read-only** mode of `build.sh` with Blood 0.0.22, clang and lld 19.1.7, full LTO and musl. Dependencies were resolved offline. The host ran Linux 6.18.60 on an AMD EPYC 7B13, with CPU affinity 10, nice 15, one linker thread, the shared benchmark lock and repositories on tmpfs. Commands ran with `LANG=C.UTF-8`, `GIT_CONFIG_NOSYSTEM=1`, an isolated home and `GIT_OPTIONAL_LOCKS=0`. Timings include process startup and captured output. On the larger history the median sampled peak RSS was 3,796 KiB for both builds over seven separate runs. The binary grew by 1,344 bytes.

## Reading loose objects

On the same 256-commit history, `diff --stat HEAD~20 HEAD` printed 633 bytes. For the loose run, all 11,479 objects were individual files and there was no `objects/pack` directory. With the fallback trap enabled, `b8759f4` lost all 60 initial paired trials to Git. The two sets of 30 had medians of 8.68 and 8.61 ms against Git's 6.08 and 6.04 ms.

A separate inotify trace of bit counted 98 object opens (24 commits, 34 trees and 40 blobs). Only three opens repeated an object. The files held 60,272 compressed bytes and decoded to 134,032 bytes including headers. Using the output limit as the initial allocation hint gave about 64 MB of initial buffer requests in total, estimated from Blood 0.0.22's input-length cap. The new hint of four times the compressed length plus 4 KiB gives about 0.64 MB in total. The 256 MiB output limit and checksum checks remain in place.

We measured two changes separately. First each worker reused its inflation tables and used the smaller hint. Then the file reader requested 512 bytes after a short read, since the next read usually returns EOF. No object cache was added. We rotated through all 24 orders of four executables twice on one core, after two warm-ups each. The timings include process startup and output capture. Every call matched Git's exit code, stdout and stderr with `BLOOD_GIT_ORIGINAL=test/exit97`.

| Loose history | Wall ms, p10 / median / p90 | Median CPU ms | Minor faults | Sampled peak RSS, KiB |
|---|---:|---:|---:|---:|
| Git 2.47.3 | 6.14 / 6.45 / 7.01 | 5.80 | 313 | 4,824 |
| bit `b8759f4` | 8.44 / 8.93 / 10.01 | 8.19 | 1,141 | 3,072 |
| Reuse tables and size the first allocation | 6.25 / 6.67 / 7.32 | 5.99 | 568 | 3,092 |
| Both changes | 5.15 / 5.41 / 6.32 | 4.77 | 316 | 3,080 |

CPU time and minor faults came from child resource usage. RSS is the median of seven separate samples of the process high-water mark. The static read-only binary shrank by 128 bytes to 2,204,592 bytes. The machine, compiler and environment matched the packed-base run above.

Two further runs rotated through all six orders of Git and the two bit builds. The new build beat `b8759f4` in all 96 loose diffstat pairs and Git in 91. These are median wall times in milliseconds. The mixed history had 26 loose objects and 11,453 packed objects.

| History and command | Trials | Git | bit `b8759f4` | Both changes |
|---|---:|---:|---:|---:|
| Loose diffstat | 48 | 6.48 | 9.15 | 5.53 |
| Loose diffstat, repeat | 48 | 6.85 | 9.42 | 5.72 |
| Mixed diffstat | 48 | 5.65 | 5.76 | 5.03 |
| Packed diffstat | 48 | 5.43 | 4.88 | 4.92 |
| Packed diffstat, repeat | 24 | 5.47 | 4.76 | 4.85 |
| Packed diffstat without deltas | 48 | 4.23 | 3.90 | 3.87 |
| Packed `grep -n useEffectEvent HEAD` | 24 | 200.41 | 56.58 | 56.74 |
| Packed `status --short` | 24 | 38.61 | 38.30 | 37.81 |
| Packed `status --porcelain -- src/mod000` | 24 | 8.13 | 5.44 | 5.21 |

Packed diffstat medians rose by 1–2%. The new build was faster in 20 of 48 pairs and 14 of 24 on repeat. Median CPU time increased from 4.28 to 4.38 ms and from 4.19 to 4.25 ms. Packed grep and short status changed direction on repeat, and filtered status split both runs evenly. The mixed short status p90 rose from 42.26 to 46.98 ms over 18 trials despite a lower median (39.05 to 38.45 ms).

## Sharing packed bases across a 200-commit diff

`git diff --stat HEAD~200 HEAD` compared `69f582a994e90c3fd9e6a32c537937593d22acef` with `af3e1a8675214bc1cd3932034036cf7a2148ecd4`. It changed 200 files and printed 5,856 bytes. The 20-commit comparison above uses a different range.

To reproduce the synthetic history, number the 10,000 files from zero. File `i` lives at `src/modDDD/fileFF.ts`, with `DDD` the zero-padded quotient of `i / 50` and `FF` the zero-padded remainder. Its first line is `export const id = I, revision = V;` with decimal file and revision numbers. Include `useEffectEvent(onChange);` on the next line if `i` is divisible by 53. Append `export function scaleJ(x: number) { return (x + J) * K; }` for `J` from 0 through 23, with `K` the directory number plus one. End each line with LF.

Use Git 2.47.3, branch `main` and identity `a <a@b>`. Revision 0 creates every file at mode 100644 in numeric order. Each subsequent revision `v` replaces file `37 * v % 10000`. Import revisions 0 through 250 with `git fast-import`, dates `1700000000 + v` seconds since the epoch in UTC and four-byte messages `c000` through `c250` without a trailing newline. Reset the synthetic worktree to HEAD and run `git repack -adqf --threads=1`. Make the last five commits with `git commit -qm cNNN path` and both dates fixed at 1700001000 UTC. Write revision 256 to files 0, 1 and 2, stage only file 0 and leave `scratch` containing `new` and LF untracked. This is the mixed case. Repack again with the same flags for the packed case or add `--window=0` for the no-delta control. The loose case unpacked the first pack into an empty object directory, added the loose objects and had no pack directory.

On `7b21d54`, two 24-pair runs took 19.69 and 20.71 ms versus Git's 13.53 and 14.83 ms. Without deltas the same runs took 13.78 and 12.58 ms versus 12.92 and 12.47 ms. With packs, `--name-only` took 7.92 ms versus 6.28 ms. Tracing the blob pairs through `git verify-pack -v` showed 3,997 entries to decode and 922 distinct entries. Adjacent file pairs within each eight-file batch shared none.

For comparisons of at least 64 files, bit now checks for an intermediate base in the delta chain that contains both blobs of each packed pair. It decodes a base ahead of time only when multiple pairs select it, sharing at most 1 MiB of blob data across workers. On this history 150 pairs selected 36 shared bases, cutting the expected number of blob decodes from 3,997 to 2,045. The tree comparison also validates each byte-identical pair of entries once. On the packed history, base sharing alone took 15.18 and 15.62 ms over two 36-trial runs, down from 18.58 and 19.07 ms. In two 32-trial comparisons of all four executables, the medians were as follows.

| Packed diffstat, ms | Git | `7b21d54` | Shared bases | Both changes |
|---|---:|---:|---:|---:|
| First run | 12.92 | 18.79 | 15.49 | 14.75 |
| Repeat | 12.64 | 18.34 | 14.91 | 14.72 |

For packed `--name-only`, the four medians were 6.78, 8.35, 8.26 and 7.84 ms respectively. The final runs used the same single-core setup and offline static read-only build as above. After two warm-ups, trials used shuffled rotations and their reversals. Every timed command matched Git 2.47.3 in exit status, stdout and stderr with `BLOOD_GIT_ORIGINAL=test/exit97`. Times below include process startup and output capture. Each cell gives median wall time / median child CPU time in milliseconds.

| Comparison | Trials | Git | `7b21d54` | Both changes |
|---|---:|---:|---:|---:|
| Packed, 200 commits | 48 | 13.31 / 12.37 | 18.75 / 17.82 | 15.20 / 14.32 |
| Packed, 200 commits, repeat | 48 | 13.59 / 12.63 | 19.29 / 18.19 | 15.31 / 14.43 |
| Mixed, 200 commits | 24 | 13.20 / 12.44 | 18.41 / 17.53 | 15.00 / 14.13 |
| Loose, 200 commits | 24 | 34.99 / 33.64 | 23.02 / 21.77 | 22.11 / 20.99 |
| No deltas, 200 commits | 24 | 13.11 / 12.27 | 13.69 / 12.87 | 13.11 / 12.25 |
| Packed, 20 commits | 24 | 4.83 / 4.40 | 4.42 / 4.01 | 4.32 / 3.92 |
| Mixed, 20 commits | 24 | 5.03 / 4.63 | 4.48 / 4.11 | 4.55 / 4.16 |
| Loose, 20 commits | 24 | 6.49 / 5.86 | 5.15 / 4.68 | 5.07 / 4.59 |
| No deltas, 20 commits | 24 | 4.65 / 4.19 | 4.14 / 3.64 | 4.26 / 3.71 |

The packed 200-commit comparison beat the old build in 92 of 96 pairs and Git in seven. Median sampled peak RSS over nine separate runs rose from 5,016 to 5,072 KiB, versus 8,604 KiB for Git. The binary grew from 2,204,592 to 2,212,528 bytes. These histories share unusually long delta chains. The 20-commit runs do not establish a speedup.

Packed `grep -n useEffectEvent HEAD` slowed by about 1.4% in both control runs (51.74 to 52.44 ms over 12 trials and 55.14 to 55.90 ms over 30). Median CPU rose from 50.41 to 50.94 ms and from 53.65 to 54.24 ms. Git took 189.51 and 196.32 ms. In the 30-trial repeat, mixed `status --short` went from 33.80 to 32.61 ms, mixed `status --porcelain -- src/mod000` from 4.09 to 4.03 ms, loose short status from 34.69 to 34.21 ms and the 20-commit no-delta diffstat from 3.31 to 3.17 ms. The initial increases for the last three controls did not repeat.

## Reusing a packed tree in a diff

First we rechecked the packed grep result above. Both rebuilt binaries matched their earlier SHA-256 checksums. For each revision we timed the original and a byte-identical copy alongside Git 2.47.3, using the same fully packed history, command and single-core setup. All five printed the same 10,206 bytes. Each row gives median wall time in milliseconds over 40 interleaved trials.

| `grep -n useEffectEvent HEAD` | Git | `7b21d54` | Copy | `fcc2b63` | Copy |
|---|---:|---:|---:|---:|---:|
| First run | 192.050 | 53.892 | 53.706 | 54.871 | 54.121 |
| Repeat | 189.673 | 53.876 | 54.234 | 54.703 | 53.683 |

Comparing the original paths alone suggests a slowdown. Comparing the copies reversed the result on repeat. Within each trial we averaged the four new-to-old time ratios across paths. The median change was +0.81% and then −0.24% for wall time, +0.89% and then −0.35% for CPU. The median paired difference between identical copies of `fcc2b63` reached 2.39%. We could not separate the earlier regression from this variation.

All 10,000 blobs fit the grep workers' existing unpacking path. Among blobs and their intermediate bases, the largest reconstructed object was 1,534 bytes, below the 256 KiB limit. The longest chain by inflated size contained 10,286 bytes of inflated entries. Only the commit and 202 trees went through the general decoder, each stored whole. We left grep unchanged.

For `diff --name-only HEAD~200 HEAD`, `fcc2b63` took 8.69 ms versus Git's 7.08 ms over 24 trials. Giving the full commit ID in place of `HEAD~200` still took 7.32 versus 6.41 ms. Tracing the 150 directory pairs through `git verify-pack -v` showed that 148 pairs had one tree built on the other. Decoding them separately visited 514 packed entries, including 148 repeats accounting for 188,273 compressed bytes. The 201 commits had no deltas.

When both trees are in the last open pack, bit now uses the same paired decoder as for blobs. It keeps the earlier entry if reached while decoding the later one, checks the object type and returns both in the requested order. This also avoids copying each tree into the history cache. History walks that already retain bases and stores with a multi-pack-index keep their existing read path.

The table gives median wall / child CPU milliseconds for the same ranges and commands as above. The names rows measure `diff --name-only`, which printed 4,200 bytes over 200 commits. Short and filtered status used `status --short` and `status --porcelain -- src/mod000`. Every timed call matched Git's exit code and both output streams with the fallback trap enabled. Each block used two warm-ups and shuffled rotations with their reversals.

| Packed command | Trials | Git | `7b21d54` | `fcc2b63` | Paired trees |
|---|---:|---:|---:|---:|---:|
| Names, 200 | 48 | 6.639 / 6.093 | 8.039 / 7.429 | 7.441 / 6.866 | 5.594 / 5.082 |
| Names, 200, repeat | 48 | 7.089 / 6.304 | 8.359 / 7.598 | 7.909 / 7.199 | 5.802 / 5.235 |
| Names, 200, reverse | 24 | 7.864 / 7.293 | 7.889 / 7.380 | 7.322 / 6.839 | 5.489 / 5.034 |
| Names, 20 | 32 | 3.023 / 2.679 | 2.600 / 2.256 | 2.525 / 2.174 | 2.197 / 1.887 |
| Diffstat, 200 | 32 | 13.362 / 12.546 | 18.884 / 17.824 | 15.229 / 14.296 | 13.135 / 12.277 |
| Diffstat, 200, repeat | 32 | 12.730 / 11.895 | 18.696 / 17.624 | 14.948 / 14.021 | 12.638 / 11.856 |
| Diffstat, 20 | 32 | 5.113 / 4.646 | 4.698 / 4.220 | 4.355 / 3.896 | 4.154 / 3.728 |
| Diffstat, 20, repeat | 32 | 4.666 / 4.263 | 4.197 / 3.823 | 4.113 / 3.709 | 3.850 / 3.483 |
| Packed grep | 32 | 191.098 / 185.029 | 55.531 / 54.047 | 53.729 / 52.234 | 54.304 / 52.589 |
| Packed grep, repeat | 32 | 188.909 / 182.667 | 54.284 / 52.726 | 55.009 / 53.523 | 52.911 / 51.294 |
| Short status | 16 | 36.504 / 35.173 | 35.616 / 34.477 | 35.170 / 34.133 | 35.513 / 34.206 |
| Short status, repeat | 16 | 38.317 / 36.539 | 37.181 / 35.992 | 36.517 / 35.306 | 36.362 / 35.057 |
| Filtered status | 24 | 7.385 / 6.618 | 4.432 / 3.839 | 4.422 / 3.805 | 4.239 / 3.848 |
| Filtered status, repeat | 24 | 7.765 / 6.644 | 4.579 / 4.067 | 4.394 / 3.846 | 4.515 / 4.005 |

The forward 200-commit names command beat `fcc2b63` in all 96 pairs and Git in 90. Diffstat beat `fcc2b63` in 58 of 64 and Git in 40. Its repeat p90 was 15.89 ms versus Git's 13.76 ms. Grep and both status controls changed direction between blocks.

In 18-trial controls for the same names command, medians went from 13.92 to 13.56 ms loose, 7.34 to 6.57 ms without deltas and 7.47 to 7.41 ms with a multi-pack-index. Git took 15.97, 7.85 and 6.68 ms respectively. With a multi-pack-index bit still lost 16 of 18 pairs to Git.

Median sampled peak RSS across seven separate runs went from 3,536 to 3,000 KiB for names, 4,212 to 3,608 KiB for diffstat and 7,436 to 7,612 KiB for packed grep. The static read-only binary grew by 1,344 bytes to 2,213,872 bytes.

## Reading tree pairs with a multi-pack-index

On the same fully packed history above, `git multi-pack-index write` left a single pack with 11,479 indexed objects. For `diff --name-only HEAD~200 HEAD` the baseline `357690b` lost 70 of 72 trials to Git 2.47.3. Median wall times were 8.34 and 8.00 ms versus Git's 7.30 and 6.95 ms. A byte-identical copy of the baseline took 8.34 and 7.87 ms. Without the multi-pack-index the same baseline took 5.69 ms versus 6.69 ms for Git.

The multi-pack-index disabled paired tree decoding. Checking the pack numbers and offsets for both trees against `git verify-pack -v` showed 150 pairs in the same pack, with 148 repeated entries out of 514 visited. Now bit looks up both trees in the multi-pack-index, validates each selected pack and marks it used. It decodes a pair together only when both entries are in the same pack. For different packs it reads the two objects independently without copying them into the history cache. Missing entries and unavailable packs still use the ordinary lookup path.

For the split control we packed all 10,478 objects reachable from `HEAD~200` separately from the 1,001 remaining objects. For the duplicate control we combined the first of those packs with the full pack and selected the older history's pack with `git multi-pack-index write --preferred-pack`. In both cases all 150 pairs crossed packs, with no shared entries to decode. We verified the indexes with `git multi-pack-index verify`.

These are median wall / child CPU milliseconds using the static read-only builds and single-core setup above. The default range is `HEAD~200 HEAD`. The reverse rows swap the revisions. Grep used `grep -n useEffectEvent HEAD`. Each block ran two warm-ups followed by shuffled rotations and their reversals. All timed commands matched Git's exit status and both output streams with `BLOOD_GIT_ORIGINAL=test/exit97`.

| Indexed command | Trials | Git | `357690b` | Indexed tree pairs |
|---|---:|---:|---:|---:|
| Names | 50 | 6.751 / 6.194 | 7.595 / 7.062 | 5.628 / 5.154 |
| Names, repeat | 50 | 6.691 / 6.119 | 7.380 / 6.810 | 5.443 / 4.951 |
| Names, reverse | 30 | 8.729 / 8.019 | 8.591 / 7.848 | 6.129 / 5.522 |
| Names, reverse, repeat | 30 | 8.027 / 7.406 | 7.444 / 6.913 | 5.491 / 4.998 |
| Names, split packs | 24 | 7.774 / 7.150 | 7.726 / 7.120 | 6.656 / 6.101 |
| Names, split packs, repeat | 24 | 7.764 / 7.195 | 7.406 / 6.821 | 6.637 / 6.059 |
| Names, duplicate objects | 24 | 7.856 / 7.264 | 7.902 / 7.267 | 6.728 / 6.175 |
| Names, duplicate objects, repeat | 24 | 7.682 / 7.089 | 7.195 / 6.681 | 6.400 / 5.869 |
| Diffstat | 24 | 13.995 / 13.074 | 16.167 / 15.081 | 13.288 / 12.379 |
| Diffstat, repeat | 24 | 12.969 / 12.107 | 14.181 / 13.376 | 12.296 / 11.513 |
| Diffstat, split packs | 12 | 12.764 / 11.913 | 15.735 / 14.731 | 14.089 / 13.126 |
| Diffstat, duplicate objects | 12 | 14.325 / 13.471 | 21.093 / 19.942 | 20.477 / 19.402 |
| Diffstat, 20 commits | 24 | 4.890 / 4.464 | 4.402 / 3.950 | 4.125 / 3.695 |
| Diffstat, 20 commits, repeat | 24 | 4.815 / 4.351 | 4.076 / 3.663 | 3.924 / 3.499 |
| Grep | 24 | 185.433 / 179.940 | 49.756 / 48.273 | 50.143 / 48.785 |
| Grep, repeat | 24 | 184.541 / 179.067 | 50.227 / 48.698 | 50.176 / 48.696 |

For forward names in one indexed pack, the new build beat the baseline in all 100 pairs and Git in 98. Independently timed copies of the binaries went from 7.51 to 5.72 ms and 7.37 to 5.51 ms, winning 99 of 100. Both the original and copy comparisons won all 60 reverse pairs against the baseline. Diffstat still lost to Git in 10 of 12 split-pack trials and all 12 duplicate-pack trials.

Without a multi-pack-index, forward names went from 5.91 to 5.87 ms and 5.59 to 5.47 ms in one pack. Loose medians were 14.42 to 14.34 ms and 13.73 to 14.11 ms. Neither control showed a consistent paired speedup. The single-pack 200-commit diffstat median rose from 13.86 to 14.24 ms in 12 trials. The indexed plain patch, `--stat -p` and abbreviated `--raw` comparisons still handed off to Git on this history, as in the baseline. Their times are excluded.

Median sampled peak RSS over seven runs fell from 3,572 to 2,860 KiB for indexed names, 4,464 to 3,532 KiB for split-pack names, 4,304 to 3,520 KiB for indexed diffstat and 7,508 to 7,476 KiB for indexed grep. The static binary grew by 576 bytes to 2,214,448 bytes.

## Sharing blob bases when the versions are in different packs

On the split and duplicate layouts above, all 200 blob pairs crossed packs. On `1836ee1`, two 24-trial runs of `diff --stat HEAD~200 HEAD` took 19.45 and 19.77 ms with duplicates versus Git 2.47.3's 14.31 and 14.20 ms. Split packs took 13.02 and 13.89 ms versus 11.42 and 11.78 ms. The baseline lost all 48 duplicate trials and 47 of 48 split trials. The corresponding `--name-only` runs took 6.38 and 6.46 ms versus Git's 7.66 and 7.54 ms.

The tree walk visited 300 distinct entries in each layout. For blobs we followed the multi-pack-index's pack and offset for each side through `git verify-pack -v`. The old versions took 1,316 visits to 238 distinct entries. The new versions took 684 visits to 200 entries for split packs and 3,797 visits to 734 entries for duplicates. The shorter chains mattered too. In the split layout all the new blobs had five entries or fewer in their chains.

For changes across packs, bit now looks for shared bases on each side independently. Short chains of three to ten entries can share a base one or two steps below the requested blob. A base must be requested twice at the same pack and offset. The existing minimum of 64 changes, 1 MiB limit and pack choices stay the same. Counting one decode per shared base gives 872 expected blob visits instead of 2,000 for split packs and 2,449 instead of 5,113 with duplicates.

These are median wall / child CPU milliseconds on the same core with the same static read-only build settings. Each block used two warm-ups and shuffled rotations with their reversals. Every timed command matched Git's exit status, stdout and stderr with `BLOOD_GIT_ORIGINAL=test/exit97`. The forward range is `HEAD~200 HEAD` unless indicated. The reverse rows swap the endpoints.

| Diffstat | Trials | Git | `1836ee1` | Independent bases |
|---|---:|---:|---:|---:|
| Duplicate | 40 | 15.557 / 14.589 | 21.320 / 20.287 | 16.357 / 15.245 |
| Duplicate, repeat | 40 | 14.645 / 13.676 | 19.858 / 18.681 | 14.883 / 13.918 |
| Duplicate, reverse | 20 | 14.277 / 13.518 | 20.070 / 19.005 | 15.863 / 14.814 |
| Duplicate, reverse, repeat | 20 | 15.323 / 14.375 | 20.472 / 19.202 | 15.204 / 14.321 |
| Split | 40 | 12.322 / 11.468 | 13.958 / 13.134 | 11.183 / 10.330 |
| Split, repeat | 40 | 12.264 / 11.284 | 13.953 / 12.930 | 10.954 / 10.091 |
| Split, reverse | 20 | 12.822 / 11.969 | 14.351 / 13.421 | 10.935 / 10.147 |
| Split, reverse, repeat | 20 | 12.211 / 11.306 | 13.875 / 12.752 | 10.697 / 9.860 |
| One indexed pack | 24 | 14.479 / 13.486 | 13.545 / 12.610 | 12.918 / 12.037 |
| One indexed pack, repeat | 24 | 13.818 / 12.903 | 14.050 / 13.043 | 13.088 / 12.144 |
| One pack without MIDX | 40 | 14.149 / 13.229 | 13.896 / 12.944 | 13.587 / 12.622 |
| One pack without MIDX, repeat | 40 | 13.289 / 12.197 | 13.037 / 12.043 | 12.437 / 11.424 |
| Duplicate, 20 commits | 18 | 4.885 / 4.444 | 4.493 / 4.062 | 4.284 / 3.892 |
| Duplicate, 20 commits, repeat | 18 | 5.544 / 5.051 | 5.041 / 4.386 | 4.848 / 4.379 |
| Split, 20 commits | 18 | 4.472 / 3.920 | 4.362 / 3.755 | 4.402 / 3.830 |
| Split, 20 commits, repeat | 18 | 4.103 / 3.664 | 3.941 / 3.528 | 3.906 / 3.449 |

In the forward duplicate trials the new build beat the baseline in 79 of 80 pairs and Git in 25. For split packs it beat the baseline in 78 of 80 and Git in 75. A byte-identical copy of the new build won 78 of 80 against the older copy with duplicates and 76 of 80 with split packs. For reverse comparisons the new build beat Git in 15 of 40 pairs with duplicates and 39 of 40 with split packs.

The earlier single-pack slowdown without a multi-pack-index changed direction on repeat. The medians for `357690b` versus `1836ee1` were 14.01 versus 13.90 ms and 12.85 versus 13.04 ms. In the duplicate layout, `diff --numstat -z HEAD~200 HEAD` went from 21.02 to 16.11 ms versus Git's 15.02 ms. With `--stat -p --full-index`, bit went from 31.01 to 22.30 ms versus Git's 19.37 ms. The default abbreviated patch still handed off to Git on these indexed histories and was excluded.

The 30-trial control reruns put `--name-only` at 5.61 ms versus 5.55 before for one indexed pack and 6.29 versus 6.40 ms with duplicates. The 20-commit indexed diffstat took 3.82 versus 3.89 ms, and 4.51 versus 4.40 ms with duplicates. With the old objects indexed and the new ones loose, the 200-commit diffstat went from 24.43 to 25.38 ms in 18 trials and from 23.30 to 23.18 ms on repeat. Split-pack `grep -n useEffectEvent HEAD` rose from 50.32 to 52.06 ms over 12 trials and from 49.41 to 49.57 ms over 24. Median paired wall time increased by 1.02% and 0.40% respectively.

Median sampled peak RSS over seven runs went from 5,844 to 5,976 KiB with duplicates and 4,588 to 4,600 KiB with split packs. Git used 9,508 and 7,428 KiB respectively. The binary shrank by 320 bytes to 2,214,128 bytes.

## Historical multi-rival measurements (`5ab98c4` and earlier)

Preserved from earlier runs (`test/page.py` from [results](results)) for cross-tool context, everyday write commands, and `gc`.

- **The machine:** a virtual one with 16 cores of an AMD EPYC and 31 GB of memory, Linux 7.0. Two more of the same size for the everyday commands and for `gc`.
- **The programs:** git 2.47.3; git 2.98.0, built with `-O3` for x86-64-v3 for the reading commands and with `-O2` for the others; gitoxide 0.62.0, its authors' binary; libgit2 2.0.0 through its own example program `lg2`. jj 0.48.0, Sapling 0.2 and Game of Trees 0.133.
- **What the others do:** gitoxide, libgit2, jj, Sapling and Game of Trees print in their own form, so they are compared by task, not by bytes. jj works on its own copy with its own index, and but for `status` and `diff` it is told not to look at the files first, its fastest way. Sapling runs in a plain git repository, which it supports but isn't made for: expect it to be much faster in a clone of its own kind.
- **How:** all programs in turn on the same files, with a warm page cache. Times are medians of up to 11 runs. bit's output had to be the same as git 2.47.3's, byte for byte, and was in every row.
- **Noise:** two passes of one build differ by 9 to 12% in the middle row and by up to 53% in the worst. A row counts as ahead or behind only when the difference is larger than 10% and than half the spread of its own runs.
- **bit's build:** the reading commands were measured with the normal build of this repository at 5ab98c4. Later fixes to how refs (bde3053) and shallow clones (1e47c94) are read aren't in these times. The everyday commands and `gc` were measured earlier the same day, before this repository's first commit (0cc5e10); which builds those were wasn't recorded.
- **Memory:** the most that the largest process of a call held, by GNU time.
- ¹ bit hands the call to git 2.47.3, so the time is git's plus the detour, about half a millisecond.

## Reading

Fastest in 73 of 160 tests, tied in 58, behind in 29. Behind by its own work: `diff --raw HEAD~3 HEAD` in t3code, 41,216 files. For 64 more tests in two repositories that nobody looks at while making bit faster: fastest in 20, tied in 20, behind in 24.

### jq, 440 files

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | jj 0.48.0 | Sapling 0.2 | Game of Trees 0.133 | Memory: bit, git 2.98.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 2.6 ms | **2.1 ms** | 2.3 ms | 6.6 ms | 16.4 ms | 12.6 ms | 208 ms | – | 6 MB, 7 MB | 1.2x slower, git 2.47.3 |
| `status` ¹ | 2.1 ms | **1.9 ms** | 1.9 ms | – | – | – | – | – | 6 MB, 7 MB | 1.1x slower, git 2.47.3 |
| `diff` ¹ | 1.7 ms | 1.6 ms | **1.3 ms** | – | 15.9 ms | 13.2 ms | 192 ms | – | 5 MB, 5 MB | 1.3x slower, git 2.98.0 |
| `diff HEAD~3 HEAD` | **4.7 ms** | 6.4 ms | 5.6 ms | – | – | 19.0 ms | 171 ms | – | 5 MB, 8 MB | 1.2x faster |
| `log --oneline -20` | **1.0 ms** | 1.4 ms | 1.5 ms | – | 26.1 ms | 10.5 ms | 173 ms | 7.6 ms | 4 MB, 6 MB | 1.5x faster |
| `log --oneline -20 -- FOLDER` ¹ | 1.9 ms | **1.7 ms** | 1.7 ms | – | – | 11.3 ms | 188 ms | 8.9 ms | 5 MB, 6 MB | 1.1x slower, git 2.47.3 |
| `log -3 --stat` ¹ | 6.5 ms | 6.1 ms | **5.4 ms** | – | – | – | – | – | 7 MB, 7 MB | 1.2x slower, git 2.98.0 |
| `show HEAD` | **3.5 ms** | 5.5 ms | 5.0 ms | – | – | 18.6 ms | 174 ms | – | 4 MB, 7 MB | 1.4x faster |
| `show HEAD:FILE` | **0.8 ms** | 1.3 ms | 1.3 ms | 3.0 ms | – | 9.1 ms | 157 ms | 7.0 ms | 3 MB, 6 MB | 1.6x faster |
| `grep -n WORD` | **3.1 ms** | 5.0 ms | 4.9 ms | – | – | – | – | – | 6 MB, 8 MB | 1.6x faster |
| `blame FILE` ¹ | 31.2 ms | 31.1 ms | **28.4 ms** | 36.6 ms | 179 ms | 76.4 ms | 244 ms | 86.7 ms | 15 MB, 15 MB | 1.1x slower, git 2.98.0 |
| `ls-files` | **0.6 ms** | 1.3 ms | 1.1 ms | 3.5 ms | 14.6 ms | 11.4 ms | 167 ms | 7.5 ms | 2 MB, 5 MB | 2.0x faster |
| `rev-parse HEAD` | **0.6 ms** | 1.0 ms | 1.0 ms | 2.9 ms | – | 10.5 ms | 8.4 ms | 2.0 ms | 3 MB, 4 MB | 1.8x faster |
| `diff --cached` | **0.9 ms** | 1.5 ms | 1.4 ms | – | – | – | – | – | 4 MB, 7 MB | 1.5x faster |
| `branch --show-current` | **0.4 ms** | 0.7 ms | 0.8 ms | – | – | – | – | – | 2 MB, 4 MB | 2.0x faster |
| `diff --raw HEAD~3 HEAD` | **0.8 ms** | 1.2 ms | 1.3 ms | 3.4 ms | – | – | – | – | 3 MB, 6 MB | 1.5x faster |

### jq, 440 files, with git’s caches on

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | jj 0.48.0 | Sapling 0.2 | Game of Trees 0.133 | Memory: bit, git 2.98.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 3.1 ms | **2.7 ms** | 3.2 ms | 8.7 ms | 17.0 ms | 14.9 ms | 202 ms | – | 6 MB, 7 MB | 1.2x slower, git 2.47.3 |
| `status` ¹ | 2.9 ms | **2.7 ms** | 3.5 ms | – | – | – | – | – | 6 MB, 6 MB | 1.1x slower, git 2.47.3 |
| `diff` ¹ | 2.5 ms | **2.3 ms** | 3.0 ms | – | 25.3 ms | 18.2 ms | 235 ms | – | 4 MB, 5 MB | 1.1x slower, git 2.47.3 |
| `diff HEAD~3 HEAD` ¹ | 7.9 ms | **7.6 ms** | 8.4 ms | – | – | 23.2 ms | 205 ms | – | 8 MB, 8 MB | level |
| `log --oneline -20` ¹ | 2.9 ms | 2.3 ms | **2.1 ms** | – | 18.1 ms | 12.6 ms | 206 ms | 8.9 ms | 6 MB, 7 MB | 1.4x slower, git 2.98.0 |
| `log --oneline -20 -- FOLDER` ¹ | 2.7 ms | 2.6 ms | **2.6 ms** | – | – | 13.7 ms | 205 ms | 10.9 ms | 6 MB, 7 MB | level |
| `log -3 --stat` ¹ | 7.9 ms | 7.1 ms | **6.9 ms** | – | – | – | – | – | 8 MB, 8 MB | 1.1x slower, git 2.98.0 |
| `show HEAD` ¹ | 7.1 ms | 6.3 ms | **6.1 ms** | – | – | 22.6 ms | 190 ms | – | 8 MB, 8 MB | 1.2x slower, git 2.98.0 |
| `show HEAD:FILE` | **0.9 ms** | 1.7 ms | 1.6 ms | 3.5 ms | – | 10.2 ms | 170 ms | 8.4 ms | 3 MB, 6 MB | 1.7x faster |
| `grep -n WORD` | **4.0 ms** | 6.5 ms | 6.7 ms | – | – | – | – | – | 7 MB, 8 MB | 1.6x faster |
| `blame FILE` ¹ | 21.2 ms | 22.0 ms | **18.8 ms** | 32.7 ms | 209 ms | 80.4 ms | 280 ms | 104 ms | 14 MB, 15 MB | 1.1x slower, git 2.98.0 |
| `ls-files` | **0.8 ms** | 1.6 ms | 2.4 ms | 4.4 ms | 16.0 ms | 14.5 ms | 194 ms | 9.4 ms | 2 MB, 5 MB | 2.0x faster |
| `rev-parse HEAD` | **0.8 ms** | 1.6 ms | 1.4 ms | 4.0 ms | – | 15.0 ms | 11.3 ms | 2.8 ms | 3 MB, 4 MB | 1.7x faster |
| `diff --cached` ¹ | 2.2 ms | **1.9 ms** | 2.5 ms | – | – | – | – | – | 6 MB, 7 MB | 1.1x slower, git 2.47.3 |
| `branch --show-current` | **0.6 ms** | 1.2 ms | 1.1 ms | – | – | – | – | – | 2 MB, 5 MB | 1.9x faster |
| `diff --raw HEAD~3 HEAD` ¹ | 2.0 ms | 1.9 ms | **1.7 ms** | 4.1 ms | – | – | – | – | 6 MB, 7 MB | 1.1x slower, git 2.98.0 |

### vite, 3,072 files

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | jj 0.48.0 | Sapling 0.2 | Game of Trees 0.133 | Memory: bit, git 2.98.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 16.1 ms | **12.7 ms** | 15.9 ms | 17.3 ms | 40.7 ms | 35.2 ms | 150 ms | – | 11 MB, 12 MB | 1.3x slower, git 2.47.3 |
| `status` ¹ | 14.4 ms | **14.1 ms** | 15.2 ms | – | – | – | – | – | 11 MB, 12 MB | level |
| `diff` ¹ | 4.0 ms | **4.0 ms** | 4.1 ms | – | 34.0 ms | 28.7 ms | 336 ms | – | 6 MB, 7 MB | level |
| `diff HEAD~3 HEAD` | **5.0 ms** | 6.3 ms | 6.1 ms | – | – | 25.3 ms | 201 ms | – | 8 MB, 10 MB | 1.2x faster |
| `log --oneline -20` | **1.0 ms** | 1.8 ms | 1.7 ms | – | 96.9 ms | 13.8 ms | 194 ms | 33.1 ms | 5 MB, 7 MB | 1.7x faster |
| `log --oneline -20 -- FOLDER` ¹ | 5.1 ms | **3.9 ms** | 4.2 ms | – | – | 19.4 ms | 203 ms | 41.8 ms | 10 MB, 10 MB | 1.3x slower, git 2.47.3 |
| `log -3 --stat` ¹ | 6.5 ms | 6.3 ms | **5.5 ms** | – | – | – | – | – | 9 MB, 10 MB | 1.2x slower, git 2.98.0 |
| `show HEAD` | **1.9 ms** | 3.2 ms | 2.8 ms | – | – | 17.8 ms | 190 ms | – | 5 MB, 8 MB | 1.5x faster |
| `show HEAD:FILE` | **0.8 ms** | 1.6 ms | 1.6 ms | 3.5 ms | – | 14.0 ms | 183 ms | 17.1 ms | 4 MB, 6 MB | 1.9x faster |
| `grep -n WORD` | **7.6 ms** | 25.5 ms | 26.6 ms | – | – | – | – | – | 13 MB, 12 MB | 3.4x faster |
| `blame FILE` ¹ | 149 ms | **149 ms** | 158 ms | 220 ms | 1.48 s | 508 ms | 803 ms | 760 ms | 54 MB, 54 MB | level |
| `ls-files` | **1.1 ms** | 2.1 ms | 1.9 ms | 5.5 ms | 16.2 ms | 24.3 ms | 281 ms | 53.4 ms | 3 MB, 6 MB | 1.7x faster |
| `rev-parse HEAD` | **0.5 ms** | 1.0 ms | 0.9 ms | 2.7 ms | – | 11.3 ms | 7.3 ms | 2.1 ms | 3 MB, 4 MB | 1.8x faster |
| `diff --cached` | **2.6 ms** | 4.0 ms | 4.2 ms | – | – | – | – | – | 9 MB, 11 MB | 1.5x faster |
| `branch --show-current` | **0.4 ms** | 0.8 ms | 0.8 ms | – | – | – | – | – | 2 MB, 5 MB | 2.2x faster |
| `diff --raw HEAD~3 HEAD` | **1.1 ms** | 1.5 ms | 1.4 ms | 3.8 ms | – | – | – | – | 6 MB, 8 MB | 1.3x faster |

### vite, 3,072 files, with git’s caches on

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | jj 0.48.0 | Sapling 0.2 | Game of Trees 0.133 | Memory: bit, git 2.98.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 4.8 ms | 5.1 ms | **4.4 ms** | 13.2 ms | 33.1 ms | 23.3 ms | 127 ms | – | 8 MB, 9 MB | 1.1x slower, git 2.98.0 |
| `status` ¹ | 4.6 ms | 4.6 ms | **3.8 ms** | – | – | – | – | – | 8 MB, 9 MB | 1.2x slower, git 2.98.0 |
| `diff` ¹ | 3.6 ms | 3.4 ms | **3.1 ms** | – | 29.7 ms | 25.3 ms | 278 ms | – | 7 MB, 7 MB | 1.2x slower, git 2.98.0 |
| `diff HEAD~3 HEAD` ¹ | 6.0 ms | 6.4 ms | **5.9 ms** | – | – | 24.0 ms | 191 ms | – | 11 MB, 11 MB | level |
| `log --oneline -20` | **1.1 ms** | 2.5 ms | 2.0 ms | – | 17.4 ms | 13.8 ms | 181 ms | 31.0 ms | 6 MB, 9 MB | 1.8x faster |
| `log --oneline -20 -- FOLDER` ¹ | 2.8 ms | **2.2 ms** | 2.9 ms | – | – | 17.4 ms | 187 ms | 44.6 ms | 11 MB, 11 MB | 1.3x slower, git 2.47.3 |
| `log -3 --stat` ¹ | 7.0 ms | 7.1 ms | **6.7 ms** | – | – | – | – | – | 11 MB, 11 MB | level |
| `show HEAD` | **1.9 ms** | 2.9 ms | 2.9 ms | – | – | 16.1 ms | 171 ms | – | 6 MB, 9 MB | 1.5x faster |
| `show HEAD:FILE` | **0.7 ms** | 1.6 ms | 1.6 ms | 3.2 ms | – | 10.5 ms | 160 ms | 15.4 ms | 4 MB, 7 MB | 2.1x faster |
| `grep -n WORD` | **7.7 ms** | 26.0 ms | 26.5 ms | – | – | – | – | – | 13 MB, 12 MB | 3.4x faster |
| `blame FILE` ¹ | 63.2 ms | **62.5 ms** | 73.6 ms | 172 ms | 1.40 s | 489 ms | 786 ms | 670 ms | 48 MB, 50 MB | level |
| `ls-files` | **1.0 ms** | 2.0 ms | 2.4 ms | 5.3 ms | 16.6 ms | 24.7 ms | 279 ms | 46.5 ms | 3 MB, 6 MB | 2.1x faster |
| `rev-parse HEAD` | **0.6 ms** | 1.0 ms | 1.2 ms | 2.8 ms | – | 12.3 ms | 8.9 ms | 2.0 ms | 3 MB, 4 MB | 1.9x faster |
| `diff --cached` ¹ | 2.3 ms | **2.3 ms** | 2.4 ms | – | – | – | – | – | 8 MB, 9 MB | level |
| `branch --show-current` | **0.4 ms** | 0.8 ms | 0.7 ms | – | – | – | – | – | 2 MB, 4 MB | 1.9x faster |
| `diff --raw HEAD~3 HEAD` ¹ | 2.4 ms | **1.7 ms** | 1.8 ms | 4.5 ms | – | – | – | – | 9 MB, 10 MB | 1.4x slower, git 2.47.3 |

### t3code, 41,216 files

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | jj 0.48.0 | Sapling 0.2 | Game of Trees 0.133 | Memory: bit, git 2.98.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `status --short` | **31.7 ms** | 70.2 ms | 71.2 ms | 78.8 ms | 215 ms | 49.5 ms | 2.75 s | – | 17 MB, 18 MB | 1.6x faster |
| `status` | **32.6 ms** | 68.9 ms | 70.6 ms | – | – | – | – | – | 17 MB, 18 MB | 2.1x faster |
| `diff` | **11.2 ms** | 13.9 ms | 13.6 ms | – | 174 ms | 49.2 ms | 2.84 s | – | 20 MB, 18 MB | 1.2x faster |
| `diff HEAD~3 HEAD` | **5.8 ms** | 8.0 ms | 6.9 ms | – | – | 27.4 ms | 203 ms | – | 12 MB, 13 MB | 1.2x faster |
| `log --oneline -20` | **1.0 ms** | 1.8 ms | 2.0 ms | – | 251 ms | 16.2 ms | 198 ms | 39.2 ms | 6 MB, 8 MB | 1.7x faster |
| `log --oneline -20 -- FOLDER` ¹ | 43.8 ms | 43.6 ms | **43.4 ms** | – | – | 133 ms | 218 ms | 201 ms | 46 MB, 46 MB | level |
| `log -3 --stat` ¹ | 7.9 ms | 7.4 ms | **6.9 ms** | – | – | – | – | – | 13 MB, 13 MB | 1.2x slower, git 2.98.0 |
| `show HEAD` | **4.0 ms** | 4.6 ms | 4.5 ms | – | – | 23.0 ms | 191 ms | – | 8 MB, 10 MB | 1.1x faster |
| `show HEAD:FILE` | **0.8 ms** | 1.7 ms | 1.4 ms | 3.7 ms | – | 12.9 ms | 166 ms | 22.6 ms | 4 MB, 7 MB | 1.7x faster |
| `grep -n WORD` | **90.8 ms** | 316 ms | 313 ms | – | – | – | – | – | 77 MB, 78 MB | 3.4x faster |
| `blame FILE` ¹ | 376 ms | 346 ms | 349 ms | 495 ms | 7.75 s | 856 ms | **209 ms** | 1.04 s | 217 MB, 218 MB | 1.8x slower, Sapling 0.2 |
| `ls-files` | **7.5 ms** | 9.6 ms | 9.3 ms | 33.0 ms | 39.8 ms | 168 ms | 3.90 s | 895 ms | 15 MB, 18 MB | 1.2x faster |
| `rev-parse HEAD` | **0.5 ms** | 1.1 ms | 1.0 ms | 3.3 ms | – | 14.3 ms | 8.4 ms | 2.1 ms | 3 MB, 5 MB | 1.8x faster |
| `diff --cached` | **4.6 ms** | 5.3 ms | 5.5 ms | – | – | – | – | – | 20 MB, 19 MB | 1.2x faster |
| `branch --show-current` | **0.6 ms** | 1.0 ms | 1.0 ms | – | – | – | – | – | 2 MB, 4 MB | 1.7x faster |
| `diff --raw HEAD~3 HEAD` | 2.5 ms | 2.4 ms | **2.1 ms** | 11.6 ms | – | – | – | – | 12 MB, 11 MB | 1.2x slower, git 2.98.0 |

### t3code, 41,216 files, with git’s caches on

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | jj 0.48.0 | Sapling 0.2 | Game of Trees 0.133 | Memory: bit, git 2.98.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 29.5 ms | **28.5 ms** | 30.1 ms | 70.5 ms | 202 ms | 41.6 ms | 2.47 s | – | 19 MB, 20 MB | level |
| `status` ¹ | 25.8 ms | **25.5 ms** | 27.1 ms | – | – | – | – | – | 19 MB, 20 MB | level |
| `diff` ¹ | 11.6 ms | **11.2 ms** | 12.4 ms | – | 163 ms | 42.7 ms | 2.61 s | – | 19 MB, 20 MB | level |
| `diff HEAD~3 HEAD` ¹ | 7.6 ms | 7.1 ms | **6.4 ms** | – | – | 24.2 ms | 177 ms | – | 14 MB, 14 MB | 1.2x slower, git 2.98.0 |
| `log --oneline -20` ¹ | 2.7 ms | **1.9 ms** | 2.4 ms | – | 21.1 ms | 15.4 ms | 178 ms | 43.8 ms | 10 MB, 10 MB | 1.4x slower, git 2.47.3 |
| `log --oneline -20 -- FOLDER` ¹ | 7.4 ms | 7.7 ms | **7.1 ms** | – | – | 119 ms | 191 ms | 192 ms | 29 MB, 30 MB | level |
| `log -3 --stat` ¹ | 6.8 ms | 6.2 ms | **5.8 ms** | – | – | – | – | – | 15 MB, 15 MB | 1.2x slower, git 2.98.0 |
| `show HEAD` ¹ | 4.9 ms | 4.3 ms | **3.6 ms** | – | – | 20.0 ms | 166 ms | – | 11 MB, 11 MB | 1.4x slower, git 2.98.0 |
| `show HEAD:FILE` | **0.9 ms** | 1.5 ms | 1.7 ms | 3.3 ms | – | 12.3 ms | 154 ms | 21.6 ms | 4 MB, 7 MB | 1.6x faster |
| `grep -n WORD` | **87.5 ms** | 306 ms | 328 ms | – | – | – | – | – | 85 MB, 79 MB | 3.5x faster |
| `blame FILE` ¹ | 54.4 ms | **52.9 ms** | 54.1 ms | 340 ms | 7.64 s | 827 ms | 196 ms | 1.01 s | 109 MB, 110 MB | level |
| `ls-files` | **7.9 ms** | 10.2 ms | 11.2 ms | 34.7 ms | 42.9 ms | 176 ms | 4.05 s | 712 ms | 15 MB, 20 MB | 1.3x faster |
| `rev-parse HEAD` | **0.6 ms** | 1.2 ms | 1.0 ms | 3.1 ms | – | 15.3 ms | 9.0 ms | 2.2 ms | 3 MB, 5 MB | 1.6x faster |
| `diff --cached` ¹ | 5.6 ms | **5.4 ms** | 6.4 ms | – | – | – | – | – | 21 MB, 21 MB | level |
| `branch --show-current` | **0.4 ms** | 0.7 ms | 0.8 ms | – | – | – | – | – | 2 MB, 5 MB | 2.0x faster |
| `diff --raw HEAD~3 HEAD` ¹ | 2.4 ms | 2.3 ms | **2.3 ms** | 11.1 ms | – | – | – | – | 11 MB, 12 MB | 1.1x slower, git 2.98.0 |

### t3code in 258 packs, 252 worktrees

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | jj 0.48.0 | Sapling 0.2 | Game of Trees 0.133 | Memory: bit, git 2.98.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `status --short` | **28.1 ms** | 63.6 ms | 66.4 ms | 73.6 ms | 213 ms | 88.9 ms | 2.60 s | – | 18 MB, 20 MB | 2.3x faster |
| `status` | **27.3 ms** | 62.7 ms | 64.2 ms | – | – | – | – | – | 17 MB, 21 MB | 2.3x faster |
| `diff` | **12.6 ms** | 16.1 ms | 15.6 ms | – | 167 ms | 88.6 ms | 2.77 s | – | 21 MB, 20 MB | 1.2x faster |
| `diff HEAD~3 HEAD` | **8.5 ms** | 10.2 ms | 9.6 ms | – | – | 52.2 ms | 439 ms | – | 12 MB, 14 MB | 1.1x faster |
| `log --oneline -20` | **3.7 ms** | 4.7 ms | 5.2 ms | – | 255 ms | 44.5 ms | 233 ms | 26.5 ms | 10 MB, 13 MB | 1.3x faster |
| `log --oneline -20 -- FOLDER` ¹ | 45.3 ms | **44.0 ms** | 45.1 ms | – | – | 149 ms | 267 ms | 596 ms | 59 MB, 59 MB | level |
| `log -3 --stat` ¹ | 9.3 ms | 8.7 ms | **7.7 ms** | – | – | – | – | – | 8 MB, 9 MB | 1.2x slower, git 2.98.0 |
| `show HEAD` | **5.4 ms** | 7.5 ms | 7.0 ms | – | – | 50.8 ms | 238 ms | – | 12 MB, 12 MB | 1.3x faster |
| `show HEAD:FILE` | **1.8 ms** | 4.2 ms | 4.3 ms | 7.2 ms | – | 41.1 ms | 233 ms | 23.5 ms | 4 MB, 10 MB | 2.3x faster |
| `grep -n WORD` | **81.2 ms** | 349 ms | 344 ms | – | – | – | – | – | 77 MB, 80 MB | 4.2x faster |
| `blame FILE` ¹ | 334 ms | 317 ms | 331 ms | 449 ms | 8.01 s | 886 ms | **272 ms** | 1.51 s | 351 MB, 352 MB | 1.2x slower, Sapling 0.2 |
| `ls-files` | **7.5 ms** | 9.7 ms | 9.8 ms | 34.3 ms | 41.5 ms | 189 ms | 4.01 s | 937 ms | 15 MB, 18 MB | 1.3x faster |
| `rev-parse HEAD` | **0.5 ms** | 1.0 ms | 1.1 ms | 6.5 ms | – | 41.0 ms | 9.6 ms | 2.4 ms | 3 MB, 5 MB | 1.9x faster |
| `diff --cached` | **5.8 ms** | 6.9 ms | 6.8 ms | – | – | – | – | – | 20 MB, 19 MB | 1.2x faster |
| `branch --show-current` | **0.4 ms** | 0.7 ms | 0.8 ms | – | – | – | – | – | 2 MB, 5 MB | 2.0x faster |
| `diff --raw HEAD~3 HEAD` | **3.6 ms** | 3.7 ms | 4.4 ms | 16.2 ms | – | – | – | – | 10 MB, 13 MB | level |

### t3code in 258 packs, 252 worktrees, with git’s caches on

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | jj 0.48.0 | Sapling 0.2 | Game of Trees 0.133 | Memory: bit, git 2.98.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 30.5 ms | **30.5 ms** | 32.4 ms | 83.4 ms | 221 ms | 97.3 ms | 2.61 s | – | 20 MB, 20 MB | level |
| `status` ¹ | 28.5 ms | **28.1 ms** | 30.9 ms | – | – | – | – | – | 19 MB, 20 MB | level |
| `diff` ¹ | 13.6 ms | **14.0 ms** | 14.7 ms | – | 182 ms | 94.5 ms | 2.91 s | – | 19 MB, 20 MB | level |
| `diff HEAD~3 HEAD` ¹ | 8.8 ms | **8.0 ms** | 8.8 ms | – | – | 56.3 ms | 441 ms | – | 14 MB, 14 MB | 1.1x slower, git 2.47.3 |
| `log --oneline -20` | **1.5 ms** | 2.6 ms | 3.2 ms | – | 23.8 ms | 44.5 ms | 237 ms | 25.4 ms | 7 MB, 10 MB | 1.7x faster |
| `log --oneline -20 -- FOLDER` ¹ | 9.5 ms | **8.7 ms** | 10.3 ms | – | – | 154 ms | 270 ms | 604 ms | 26 MB, 26 MB | 1.1x slower, git 2.47.3 |
| `log -3 --stat` ¹ | 7.8 ms | 7.6 ms | **6.6 ms** | – | – | – | – | – | 14 MB, 15 MB | 1.2x slower, git 2.98.0 |
| `show HEAD` | **4.3 ms** | 5.2 ms | 5.9 ms | – | – | 54.1 ms | 235 ms | – | 10 MB, 12 MB | 1.2x faster |
| `show HEAD:FILE` | **1.2 ms** | 2.2 ms | 2.4 ms | 7.7 ms | – | 43.4 ms | 229 ms | 26.6 ms | 4 MB, 7 MB | 1.9x faster |
| `grep -n WORD` | **70.5 ms** | 310 ms | 305 ms | – | – | – | – | – | 95 MB, 78 MB | 4.3x faster |
| `blame FILE` ¹ | 59.2 ms | **58.5 ms** | 60.1 ms | 354 ms | 8.28 s | 895 ms | 282 ms | 1.53 s | 120 MB, 121 MB | level |
| `ls-files` | **8.0 ms** | 10.1 ms | 10.6 ms | 37.2 ms | 44.7 ms | 231 ms | 4.16 s | 916 ms | 16 MB, 20 MB | 1.3x faster |
| `rev-parse HEAD` | **0.9 ms** | 1.3 ms | 1.1 ms | 7.5 ms | – | 45.7 ms | 11.6 ms | 2.4 ms | 3 MB, 5 MB | 1.3x faster |
| `diff --cached` ¹ | 6.6 ms | **6.0 ms** | 7.6 ms | – | – | – | – | – | 21 MB, 22 MB | 1.1x slower, git 2.47.3 |
| `branch --show-current` | **0.4 ms** | 0.9 ms | 0.9 ms | – | – | – | – | – | 2 MB, 5 MB | 2.2x faster |
| `diff --raw HEAD~3 HEAD` ¹ | 3.1 ms | **3.2 ms** | 3.6 ms | 16.3 ms | – | – | – | – | 12 MB, 12 MB | level |

### Linux, 98,139 files

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | jj 0.48.0 | Sapling 0.2 | Game of Trees 0.133 | Memory: bit, git 2.98.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 105 ms | **101 ms** | 105 ms | 175 ms | 381 ms | 2.19 s | over 20 s | – | 31 MB, 31 MB | level |
| `status` ¹ | 92.2 ms | **91.8 ms** | 97.0 ms | – | – | – | – | – | 31 MB, 31 MB | level |
| `diff` ¹ | 23.1 ms | 23.6 ms | **22.5 ms** | – | 275 ms | 154 ms | 3.21 s | – | 31 MB, 31 MB | level |
| `diff HEAD~3 HEAD` ¹ | 117 ms | 118 ms | **106 ms** | – | – | – | 700 ms | – | 221 MB, 223 MB | 1.1x slower, git 2.98.0 |
| `log --oneline -20` | **2.7 ms** | 5.0 ms | 4.6 ms | – | over 20 s | 114 ms | 197 ms | 507 ms | 16 MB, 22 MB | 1.7x faster |
| `log --oneline -20 -- FOLDER` ¹ | 25.9 ms | **25.2 ms** | 25.8 ms | – | – | 500 ms | 289 ms | 518 ms | 178 MB, 178 MB | level |
| `log -3 --stat` ¹ | 1.9 ms | **1.7 ms** | 1.7 ms | – | – | – | – | – | 8 MB, 8 MB | 1.1x slower, git 2.47.3 |
| `show HEAD` ¹ | 459 ms | **461 ms** | 482 ms | – | – | – | – | – | 544 MB, 543 MB | level |
| `show HEAD:FILE` | **0.9 ms** | 2.3 ms | 2.3 ms | 29.1 ms | – | 97.9 ms | 157 ms | 473 ms | 4 MB, 8 MB | 2.5x faster |
| `grep -n WORD` ¹ | 705 ms | 739 ms | **721 ms** | – | – | – | – | – | 151 MB, 156 MB | level |
| `blame FILE` ¹ | 2.24 s | 1.89 s | **1.72 s** | 2.73 s | over 20 s | over 20 s | 5.21 s | 4.84 s | 1.7 GB, 1.7 GB | 1.3x slower, git 2.98.0 |
| `ls-files` | **14.7 ms** | 16.4 ms | 18.0 ms | 55.3 ms | 73.0 ms | 540 ms | 12 s | 1.14 s | 28 MB, 31 MB | 1.1x faster |
| `rev-parse HEAD` | **0.7 ms** | 1.4 ms | 1.2 ms | 30.0 ms | – | 122 ms | 8.5 ms | 2.2 ms | 2 MB, 4 MB | 1.8x faster |
| `diff --cached` ¹ | 9.1 ms | 9.3 ms | **9.3 ms** | – | – | – | – | – | 31 MB, 32 MB | level |
| `branch --show-current` | **0.5 ms** | 0.9 ms | 1.0 ms | – | – | – | – | – | 2 MB, 4 MB | 1.8x faster |
| `diff --raw HEAD~3 HEAD` ¹ | 13.3 ms | **13.5 ms** | 14.4 ms | 64.6 ms | – | – | – | – | 161 MB, 162 MB | level |

### Linux, 98,139 files, with git’s caches on

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | jj 0.48.0 | Sapling 0.2 | Game of Trees 0.133 | Memory: bit, git 2.98.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 47.2 ms | 47.7 ms | **27.3 ms** | 149 ms | 408 ms | 332 ms | 3.38 s | – | 32 MB, 32 MB | 1.7x slower, git 2.98.0 |
| `status` ¹ | 45.9 ms | 45.1 ms | **24.1 ms** | – | – | – | – | – | 32 MB, 32 MB | 1.9x slower, git 2.98.0 |
| `diff` ¹ | 24.5 ms | 23.6 ms | **11.7 ms** | – | 300 ms | 178 ms | 3.63 s | – | 32 MB, 32 MB | 2.1x slower, git 2.98.0 |
| `diff HEAD~3 HEAD` ¹ | 124 ms | 123 ms | **118 ms** | – | – | – | 733 ms | – | 228 MB, 230 MB | level |
| `log --oneline -20` ¹ | 5.4 ms | **3.9 ms** | 4.2 ms | – | 1.54 s | 133 ms | 201 ms | 510 ms | 22 MB, 22 MB | 1.4x slower, git 2.47.3 |
| `log --oneline -20 -- FOLDER` ¹ | 11.8 ms | **9.0 ms** | 10.1 ms | – | – | 625 ms | 350 ms | 533 ms | 122 MB, 122 MB | 1.3x slower, git 2.47.3 |
| `log -3 --stat` ¹ | 2.3 ms | **1.9 ms** | 1.9 ms | – | – | – | – | – | 10 MB, 10 MB | 1.2x slower, git 2.47.3 |
| `show HEAD` ¹ | 514 ms | **483 ms** | 493 ms | – | – | – | – | – | 584 MB, 583 MB | 1.1x slower, git 2.47.3 |
| `show HEAD:FILE` | **1.3 ms** | 2.8 ms | 2.8 ms | 4.3 ms | – | 135 ms | 198 ms | 482 ms | 4 MB, 8 MB | 2.1x faster |
| `grep -n WORD` ¹ | 917 ms | 988 ms | **760 ms** | – | – | – | – | – | 150 MB, 153 MB | 1.2x slower, git 2.98.0 |
| `blame FILE` ¹ | 937 ms | 889 ms | **710 ms** | 2.47 s | over 20 s | over 20 s | 5.76 s | 5.39 s | 1.1 GB, 1.1 GB | 1.3x slower, git 2.98.0 |
| `ls-files` | 16.8 ms | 17.6 ms | **15.9 ms** | 61.2 ms | 86.7 ms | 520 ms | 13 s | 1.18 s | 28 MB, 32 MB | 1.1x slower, git 2.98.0 |
| `rev-parse HEAD` | **0.9 ms** | 1.2 ms | 1.2 ms | 3.9 ms | – | 150 ms | 10.5 ms | 2.5 ms | 2 MB, 5 MB | 1.3x faster |
| `diff --cached` ¹ | 7.9 ms | 7.2 ms | **6.9 ms** | – | – | – | – | – | 33 MB, 34 MB | 1.1x slower, git 2.98.0 |
| `branch --show-current` | **0.7 ms** | 1.0 ms | 0.8 ms | – | – | – | – | – | 2 MB, 4 MB | 1.2x faster |
| `diff --raw HEAD~3 HEAD` ¹ | 19.5 ms | 19.6 ms | **17.8 ms** | 47.0 ms | – | – | – | – | 164 MB, 165 MB | 1.1x slower, git 2.98.0 |

### GitHub CLI (second set)

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | jj 0.48.0 | Sapling 0.2 | Game of Trees 0.133 | Memory: bit, git 2.98.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 8.2 ms | **7.2 ms** | 7.8 ms | 11.5 ms | 25.1 ms | 20.0 ms | 85.1 ms | – | 13 MB, 13 MB | 1.1x slower, git 2.47.3 |
| `status` ¹ | 6.8 ms | **6.7 ms** | 7.0 ms | – | – | – | – | – | 13 MB, 13 MB | level |
| `diff` ¹ | 3.9 ms | 3.3 ms | **3.2 ms** | – | 30.0 ms | 22.8 ms | 263 ms | – | 6 MB, 6 MB | 1.2x slower, git 2.98.0 |
| `diff HEAD~3 HEAD` | **2.8 ms** | 3.4 ms | 3.7 ms | – | – | – | 598 ms | – | 5 MB, 8 MB | 1.2x faster |
| `log --oneline -20` | **1.9 ms** | 2.6 ms | 2.3 ms | – | – | 16.7 ms | 234 ms | 21.7 ms | 5 MB, 7 MB | 1.3x faster |
| `log --oneline -20 -- FOLDER` ¹ | 7.9 ms | 8.2 ms | **7.7 ms** | – | – | 47.1 ms | 236 ms | 38.8 ms | 11 MB, 12 MB | level |
| `log -3 --stat` ¹ | 5.4 ms | 4.8 ms | **4.5 ms** | – | – | – | – | – | 7 MB, 8 MB | 1.2x slower, git 2.98.0 |
| `show HEAD` ¹ | 4.6 ms | **2.9 ms** | 3.2 ms | – | – | 32.8 ms | 565 ms | – | 7 MB, 8 MB | 1.6x slower, git 2.47.3 |
| `show HEAD:FILE` | **1.3 ms** | 2.1 ms | 1.9 ms | 4.4 ms | – | 14.3 ms | 201 ms | 17.5 ms | 3 MB, 6 MB | 1.4x faster |
| `grep -n WORD` | **14.3 ms** | 22.9 ms | 22.4 ms | – | – | – | – | – | 22 MB, 19 MB | 1.6x faster |
| `blame FILE` ¹ | 46.2 ms | 46.8 ms | **45.0 ms** | 65.4 ms | 255 ms | 324 ms | 278 ms | 152 ms | 31 MB, 31 MB | level |
| `ls-files` | **1.0 ms** | 1.8 ms | 1.8 ms | 4.6 ms | 16.0 ms | 19.6 ms | 234 ms | 31.5 ms | 2 MB, 5 MB | 1.7x faster |
| `rev-parse HEAD` | **0.9 ms** | 1.4 ms | 1.2 ms | 3.9 ms | – | 14.6 ms | 9.9 ms | 2.8 ms | 2 MB, 4 MB | 1.5x faster |
| `diff --cached` | **3.2 ms** | 4.1 ms | 3.5 ms | – | – | – | – | – | 10 MB, 13 MB | 1.1x faster |
| `branch --show-current` | **0.6 ms** | 1.0 ms | 0.8 ms | – | – | – | – | – | 2 MB, 4 MB | 1.4x faster |
| `diff --raw HEAD~3 HEAD` | **1.4 ms** | 1.6 ms | 1.5 ms | 4.2 ms | – | – | – | – | 4 MB, 7 MB | 1.1x faster |

### GitHub CLI, with git’s caches on (second set)

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | jj 0.48.0 | Sapling 0.2 | Game of Trees 0.133 | Memory: bit, git 2.98.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 5.3 ms | 4.8 ms | **4.3 ms** | 11.5 ms | 25.3 ms | 18.1 ms | 90.3 ms | – | 7 MB, 8 MB | 1.2x slower, git 2.98.0 |
| `status` ¹ | 5.1 ms | 4.2 ms | **3.8 ms** | – | – | – | – | – | 7 MB, 8 MB | 1.4x slower, git 2.98.0 |
| `diff` ¹ | 3.8 ms | **3.2 ms** | 3.4 ms | – | 23.6 ms | 20.4 ms | 237 ms | – | 6 MB, 7 MB | 1.2x slower, git 2.47.3 |
| `diff HEAD~3 HEAD` ¹ | 3.6 ms | **2.9 ms** | 2.9 ms | – | – | – | 465 ms | – | 9 MB, 9 MB | 1.3x slower, git 2.47.3 |
| `log --oneline -20` | **1.6 ms** | 2.3 ms | 3.0 ms | – | – | 14.4 ms | 203 ms | 19.1 ms | 6 MB, 9 MB | 1.4x faster |
| `log --oneline -20 -- FOLDER` ¹ | 3.9 ms | 3.8 ms | **3.2 ms** | – | – | 33.0 ms | 193 ms | 33.1 ms | 12 MB, 12 MB | 1.2x slower, git 2.98.0 |
| `log -3 --stat` ¹ | 4.1 ms | 3.5 ms | **3.4 ms** | – | – | – | – | – | 9 MB, 9 MB | 1.2x slower, git 2.98.0 |
| `show HEAD` ¹ | 3.4 ms | **2.4 ms** | 2.5 ms | – | – | 22.0 ms | 455 ms | – | 9 MB, 9 MB | 1.4x slower, git 2.47.3 |
| `show HEAD:FILE` | **1.1 ms** | 1.5 ms | 1.5 ms | 3.2 ms | – | 10.2 ms | 168 ms | 13.8 ms | 3 MB, 6 MB | 1.3x faster |
| `grep -n WORD` | **11.7 ms** | 19.2 ms | 19.5 ms | – | – | – | – | – | 22 MB, 18 MB | 1.6x faster |
| `blame FILE` ¹ | 16.1 ms | 17.4 ms | **15.7 ms** | 45.8 ms | 274 ms | 343 ms | 286 ms | 155 ms | 26 MB, 26 MB | level |
| `ls-files` | **1.1 ms** | 1.7 ms | 2.2 ms | 4.6 ms | 16.4 ms | 19.0 ms | 226 ms | 25.8 ms | 3 MB, 5 MB | 1.5x faster |
| `rev-parse HEAD` | **0.8 ms** | 1.3 ms | 1.3 ms | 3.6 ms | – | 15.1 ms | 9.5 ms | 2.7 ms | 2 MB, 4 MB | 1.5x faster |
| `diff --cached` ¹ | 2.6 ms | **1.9 ms** | 2.7 ms | – | – | – | – | – | 7 MB, 8 MB | 1.4x slower, git 2.47.3 |
| `branch --show-current` | **0.5 ms** | 1.0 ms | 1.0 ms | – | – | – | – | – | 2 MB, 5 MB | 1.8x faster |
| `diff --raw HEAD~3 HEAD` ¹ | 2.2 ms | 1.9 ms | **1.7 ms** | 4.5 ms | – | – | – | – | 8 MB, 9 MB | 1.3x slower, git 2.98.0 |

### git (second set)

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | jj 0.48.0 | Sapling 0.2 | Game of Trees 0.133 | Memory: bit, git 2.98.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 8.7 ms | 8.8 ms | **8.6 ms** | 12.2 ms | 33.9 ms | 39.9 ms | 326 ms | – | 20 MB, 21 MB | level |
| `status` ¹ | 10.3 ms | **8.6 ms** | 10.5 ms | – | – | – | – | – | 20 MB, 21 MB | 1.2x slower, git 2.47.3 |
| `diff` ¹ | 5.4 ms | **5.1 ms** | 5.2 ms | – | 32.3 ms | 43.2 ms | 306 ms | – | 8 MB, 8 MB | level |
| `diff HEAD~3 HEAD` ¹ | 2.8 ms | **2.3 ms** | 2.5 ms | – | – | – | 169 ms | – | 8 MB, 8 MB | 1.2x slower, git 2.47.3 |
| `log --oneline -20` ¹ | 2.7 ms | 2.4 ms | **2.2 ms** | – | – | 17.5 ms | 191 ms | 63.8 ms | 9 MB, 10 MB | 1.2x slower, git 2.98.0 |
| `log --oneline -20 -- FOLDER` ¹ | 8.0 ms | **6.4 ms** | 6.7 ms | – | – | 108 ms | 285 ms | 92.2 ms | 17 MB, 18 MB | 1.3x slower, git 2.47.3 |
| `log -3 --stat` ¹ | 4.3 ms | 3.7 ms | **3.5 ms** | – | – | – | – | – | 8 MB, 8 MB | 1.2x slower, git 2.98.0 |
| `show HEAD` ¹ | 3.8 ms | 3.7 ms | **3.3 ms** | – | – | 7.39 s | 279 ms | – | 7 MB, 8 MB | 1.1x slower, git 2.98.0 |
| `show HEAD:FILE` | **2.0 ms** | 3.8 ms | 3.4 ms | 5.8 ms | – | 24.6 ms | 251 ms | 44.0 ms | 4 MB, 6 MB | 1.7x faster |
| `grep -n WORD` ¹ | 48.3 ms | **45.5 ms** | 47.5 ms | – | – | – | – | – | 18 MB, 20 MB | 1.1x slower, git 2.47.3 |
| `blame FILE` ¹ | 905 ms | 906 ms | **760 ms** | 1.38 s | over 20 s | 15 s | 8.44 s | 5.20 s | 288 MB, 288 MB | 1.2x slower, git 2.98.0 |
| `ls-files` | **1.6 ms** | 2.3 ms | 2.3 ms | 6.4 ms | 17.6 ms | 33.5 ms | 2.05 s | 33.4 ms | 3 MB, 6 MB | 1.4x faster |
| `rev-parse HEAD` | **0.8 ms** | 1.4 ms | 1.2 ms | 4.3 ms | – | 23.6 ms | 10.3 ms | 2.5 ms | 2 MB, 4 MB | 1.5x faster |
| `diff --cached` ¹ | 6.2 ms | 5.7 ms | **5.4 ms** | – | – | – | – | – | 20 MB, 21 MB | 1.1x slower, git 2.98.0 |
| `branch --show-current` | **0.7 ms** | 0.9 ms | 1.1 ms | – | – | – | – | – | 2 MB, 4 MB | 1.3x faster |
| `diff --raw HEAD~3 HEAD` ¹ | 2.2 ms | **1.9 ms** | 2.0 ms | 4.4 ms | – | – | – | – | 7 MB, 8 MB | 1.2x slower, git 2.47.3 |

### git, with git’s caches on (second set)

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | jj 0.48.0 | Sapling 0.2 | Game of Trees 0.133 | Memory: bit, git 2.98.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 4.9 ms | **4.3 ms** | 5.5 ms | 12.7 ms | 32.4 ms | 39.4 ms | 316 ms | – | 7 MB, 8 MB | 1.1x slower, git 2.47.3 |
| `status` ¹ | 4.9 ms | **4.3 ms** | 4.8 ms | – | – | – | – | – | 7 MB, 8 MB | 1.1x slower, git 2.47.3 |
| `diff` ¹ | 6.2 ms | **5.2 ms** | 5.7 ms | – | 34.5 ms | 41.9 ms | 317 ms | – | 8 MB, 8 MB | 1.2x slower, git 2.47.3 |
| `diff HEAD~3 HEAD` ¹ | 3.2 ms | **2.3 ms** | 2.6 ms | – | – | – | 171 ms | – | 9 MB, 10 MB | 1.4x slower, git 2.47.3 |
| `log --oneline -20` ¹ | 2.7 ms | **2.3 ms** | 2.5 ms | – | – | 17.3 ms | 178 ms | 59.7 ms | 13 MB, 14 MB | 1.1x slower, git 2.47.3 |
| `log --oneline -20 -- FOLDER` ¹ | 4.6 ms | **4.7 ms** | 4.9 ms | – | – | 96.3 ms | 275 ms | 81.8 ms | 22 MB, 22 MB | level |
| `log -3 --stat` ¹ | 2.6 ms | 2.3 ms | **2.2 ms** | – | – | – | – | – | 10 MB, 10 MB | 1.2x slower, git 2.98.0 |
| `show HEAD` ¹ | 3.1 ms | 3.1 ms | **3.0 ms** | – | – | 6.35 s | 186 ms | – | 9 MB, 9 MB | level |
| `show HEAD:FILE` | **1.1 ms** | 2.0 ms | 1.9 ms | 3.5 ms | – | 14.9 ms | 156 ms | 25.1 ms | 4 MB, 7 MB | 1.7x faster |
| `grep -n WORD` ¹ | 40.2 ms | **40.3 ms** | 42.3 ms | – | – | – | – | – | 18 MB, 19 MB | level |
| `blame FILE` ¹ | 662 ms | 649 ms | **509 ms** | 1.23 s | over 20 s | 15 s | 8.12 s | 5.25 s | 260 MB, 260 MB | 1.3x slower, git 2.98.0 |
| `ls-files` | **1.6 ms** | 2.6 ms | 3.0 ms | 7.1 ms | 26.1 ms | 37.7 ms | 2.10 s | 34.2 ms | 3 MB, 6 MB | 1.6x faster |
| `rev-parse HEAD` | **0.7 ms** | 1.0 ms | 1.1 ms | 3.0 ms | – | 17.2 ms | 8.2 ms | 2.2 ms | 2 MB, 4 MB | 1.3x faster |
| `diff --cached` ¹ | 2.8 ms | **2.2 ms** | 2.6 ms | – | – | – | – | – | 8 MB, 8 MB | 1.3x slower, git 2.47.3 |
| `branch --show-current` | **0.6 ms** | 0.8 ms | 0.7 ms | – | – | – | – | – | 2 MB, 5 MB | 1.2x faster |
| `diff --raw HEAD~3 HEAD` ¹ | 2.4 ms | **1.8 ms** | 2.1 ms | 4.8 ms | – | – | – | – | 8 MB, 9 MB | 1.3x slower, git 2.47.3 |

"With git's caches on" means a commit graph with changed paths, a multi-pack index with bitmap, the untracked cache and the file system monitor.

## Everyday commands

A made-up project of 20,000 files and 300 commits, in memory. bit answers all of these itself.

| Command | bit | git 2.47.3 | git 2.98.0 | Memory: bit, git 2.98.0 | Against the best other |
|---|---:|---:|---:|---:|---|
| `status --short` | **8.2 ms** | 18.0 ms | 19.5 ms | 9 MB, 10 MB | 2.2x faster |
| `diff`, one file changed | **6.6 ms** | 7.4 ms | 7.0 ms | 10 MB, 9 MB | 1.1x faster |
| `log --oneline -20` | **1.1 ms** | 2.0 ms | 2.3 ms | 4 MB, 6 MB | 1.8x faster |
| `show HEAD` | **1.6 ms** | 2.0 ms | 2.0 ms | 6 MB, 6 MB | 1.3x faster |
| `grep -n -w WORD` | **38.4 ms** | 135 ms | 137 ms | 8 MB, 10 MB | 3.5x faster |
| `diff HEAD~50 HEAD` | 5.0 ms | 4.5 ms | **4.3 ms** | 9 MB, 10 MB | 1.2x slower, git 2.98.0 |
| `ls-files` | **3.4 ms** | 4.6 ms | 4.3 ms | 8 MB, 9 MB | 1.3x faster |
| `add -A`, 20,000 new files | **166 ms** | 789 ms | 867 ms | 17 MB, 10 MB | 4.8x faster |
| `add -A`, one file changed | **10.7 ms** | 15.8 ms | 17.7 ms | 11 MB, 9 MB | 1.5x faster |
| `commit -am`, one file | **9.5 ms** | 11.8 ms | 11.4 ms | 9 MB, 10 MB | 1.2x faster |
| `switch`, 4,000 files differ | **38.3 ms** | 118 ms | 126 ms | 25 MB, 28 MB | 3.1x faster |
| `switch`, 58 files differ | **14.8 ms** | 18.3 ms | 18.9 ms | 12 MB, 16 MB | 1.2x faster |
| `restore`, one file | **6.5 ms** | 8.2 ms | 8.4 ms | 8 MB, 10 MB | 1.3x faster |
| `reset --hard`, one file | **15.8 ms** | 36.5 ms | 37.6 ms | 10 MB, 12 MB | 2.3x faster |

## Clean-up

A clone made from git's own public history. Once whole, 8.6 GB; once `blob:none` with three remotes and 72,000 refs. git ran once each, bit three times. All three keep the same objects.

| Command | bit | git 2.47.3 | git 2.98.0 | Memory: bit, git 2.98.0 | Against the best other |
|---|---:|---:|---:|---:|---|
| `gc`, 7,400 packs | **15 s** | 306 s | 225 s | 2.6 GB, 2.0 GB | 14.6x faster |
| `gc`, 7,400 packs, partial clone | **17 s** | 319 s | 424 s | 1.2 GB, 697 MB | 18.3x faster |

The pack afterwards: bit 237 MB against git's 227 MB in the whole clone, 143 MB against 195 MB in the partial one.

## Cold

Not measured with this build. In an earlier one, with nothing in the page cache, bit was ahead in 5 of 48 rows, level in 10 and behind in 33.

## Repeat it

```sh
test/climb/opponents.sh && test/climb/shapes.sh jq vite t3code split linux   # rivals and repositories, in ~/climb
test/climb/climb.py dist/git                                                 # reading
test/everyday.py 11 --rival git-2.98=/opt/git-2.98.0/bin/git                  # everyday commands
test/gc/mkcase.py; test/gc/mkpartial.py                                      # the clones for gc, in ~/bit-case
```
