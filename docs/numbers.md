# Numbers

Everything the [README](../README.md) quotes, and all the rest. `test/page.py` writes this page from [results](results).

- **The machine:** a virtual one with 16 cores of an AMD EPYC and 31 GB of memory, Linux 7.0. Two more of the same size for the everyday commands and for `gc`.
- **The programs:** git 2.47.3; git 2.98.0, built with `-O3` for x86-64-v3 for the reading commands and with `-O2` for the others; gitoxide 0.62.0, its authors' binary; libgit2 2.0.0 through its own example program `lg2`. jj, Sapling and Game of Trees follow.
- **How:** all programs in turn on the same files, with a warm page cache. Times are medians of up to 11 runs. The second set was measured in two passes, shown as their mean. bit's output had to be the same as git 2.47.3's, byte for byte, and was in every row. gitoxide and libgit2 print in their own form, so they are compared by work, not by bytes.
- **Noise:** two passes of one build differ by 9 to 12% in the middle row and by up to 53% in the worst. A row counts as ahead or behind only when the difference is larger than 10% and than half the spread of its own runs.
- **bit's build:** the reading commands were measured with the code just before this one, the second set with a slightly older one; nothing in how they read has changed since.
- **Memory:** the most that the largest process of a call held, by GNU time.
- ¹ bit hands the call to git 2.47.3, so the time is git's plus the detour, about half a millisecond.

## Reading

Fastest of all in 66 of 160 rows, level in 58, behind in 36. For 60 more rows in two repositories that nobody looks at while making bit faster: ahead in 21, level in 22, behind in 17.

### jq, 440 files

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | Memory: bit, git 2.98.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 3.7 ms | 3.5 ms | **2.8 ms** | 9.3 ms | 23.6 ms | 6 MB, 7 MB | 1.3x slower, git 2.98.0 |
| `status` ¹ | 3.9 ms | 3.9 ms | **3.4 ms** | – | – | 6 MB, 7 MB | 1.1x slower, git 2.98.0 |
| `diff` ¹ | 2.0 ms | 1.6 ms | **1.6 ms** | – | 17.2 ms | 5 MB, 5 MB | 1.3x slower, git 2.98.0 |
| `diff HEAD~3 HEAD` | **4.9 ms** | 6.4 ms | 5.8 ms | – | – | 5 MB, 8 MB | 1.2x faster |
| `log --oneline -20` | **1.1 ms** | 2.0 ms | 2.2 ms | – | 29.5 ms | 4 MB, 6 MB | 1.8x faster |
| `log --oneline -20 -- FOLDER` ¹ | 2.6 ms | 2.3 ms | **2.2 ms** | – | – | 5 MB, 6 MB | 1.2x slower, git 2.98.0 |
| `log -3 --stat` ¹ | 8.0 ms | **7.6 ms** | 7.9 ms | – | – | 7 MB, 8 MB | level |
| `show HEAD` | **5.0 ms** | 7.9 ms | 6.2 ms | – | – | 5 MB, 7 MB | 1.2x faster |
| `show HEAD:FILE` | **1.0 ms** | 2.0 ms | 1.5 ms | 3.8 ms | – | 4 MB, 6 MB | 1.5x faster |
| `grep -n WORD` | **4.2 ms** | 7.1 ms | 7.2 ms | – | – | 7 MB, 8 MB | 1.7x faster |
| `blame FILE` ¹ | 32.9 ms | 35.7 ms | **30.8 ms** | 39.3 ms | 204 ms | 15 MB, 15 MB | 1.1x slower, git 2.98.0 |
| `ls-files` | **0.8 ms** | 1.7 ms | 1.5 ms | 3.8 ms | 15.5 ms | 3 MB, 5 MB | 1.8x faster |
| `rev-parse HEAD` | **0.6 ms** | 1.1 ms | 1.1 ms | 3.2 ms | – | 3 MB, 5 MB | 1.8x faster |
| `diff --cached` | **1.1 ms** | 1.5 ms | 1.8 ms | – | – | 5 MB, 7 MB | 1.3x faster |
| `branch --show-current` | **0.6 ms** | 1.0 ms | 1.1 ms | – | – | 3 MB, 5 MB | 1.7x faster |
| `diff --raw HEAD~3 HEAD` | **0.9 ms** | 1.4 ms | 1.7 ms | 4.2 ms | – | 4 MB, 6 MB | 1.4x faster |

### vite, 3,072 files

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | Memory: bit, git 2.98.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 11.6 ms | **11.1 ms** | 11.7 ms | 15.3 ms | 36.4 ms | 11 MB, 12 MB | level |
| `status` ¹ | 11.2 ms | 12.0 ms | **11.4 ms** | – | – | 11 MB, 12 MB | level |
| `diff` ¹ | 3.9 ms | **4.0 ms** | 4.1 ms | – | 31.8 ms | 6 MB, 7 MB | level |
| `diff HEAD~3 HEAD` | **6.0 ms** | 6.8 ms | 6.3 ms | – | – | 8 MB, 10 MB | 1.1x faster |
| `log --oneline -20` | **1.5 ms** | 2.1 ms | 2.2 ms | – | 96.5 ms | 5 MB, 7 MB | 1.4x faster |
| `log --oneline -20 -- FOLDER` ¹ | 4.8 ms | 4.3 ms | **3.8 ms** | – | – | 10 MB, 10 MB | 1.2x slower, git 2.98.0 |
| `log -3 --stat` ¹ | 7.1 ms | 6.7 ms | **5.9 ms** | – | – | 9 MB, 10 MB | 1.2x slower, git 2.98.0 |
| `show HEAD` | **2.2 ms** | 3.3 ms | 2.6 ms | – | – | 6 MB, 8 MB | 1.2x faster |
| `show HEAD:FILE` | **0.9 ms** | 1.9 ms | 1.7 ms | 3.2 ms | – | 4 MB, 6 MB | 1.9x faster |
| `grep -n WORD` | **8.6 ms** | 27.4 ms | 26.5 ms | – | – | 13 MB, 12 MB | 3.1x faster |
| `blame FILE` ¹ | 155 ms | **155 ms** | 180 ms | 216 ms | 1.36 s | 54 MB, 55 MB | level |
| `ls-files` | **1.2 ms** | 2.2 ms | 2.2 ms | 6.1 ms | 17.2 ms | 4 MB, 6 MB | 1.8x faster |
| `rev-parse HEAD` | **0.7 ms** | 1.1 ms | 1.0 ms | 3.2 ms | – | 3 MB, 5 MB | 1.5x faster |
| `diff --cached` | **3.0 ms** | 5.2 ms | 4.5 ms | – | – | 10 MB, 12 MB | 1.5x faster |
| `branch --show-current` | **0.7 ms** | 1.0 ms | 1.2 ms | – | – | 3 MB, 5 MB | 1.5x faster |
| `diff --raw HEAD~3 HEAD` | **1.1 ms** | 1.7 ms | 1.6 ms | 3.9 ms | – | 6 MB, 9 MB | 1.4x faster |

### t3code, 41,216 files

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | Memory: bit, git 2.98.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---:|---|
| `status --short` | **30.0 ms** | 65.9 ms | 77.5 ms | 78.7 ms | 209 ms | 18 MB, 19 MB | 2.2x faster |
| `status` | **26.7 ms** | 63.6 ms | 72.2 ms | – | – | 17 MB, 19 MB | 2.4x faster |
| `diff` | **11.7 ms** | 14.4 ms | 15.2 ms | – | 169 ms | 20 MB, 19 MB | 1.2x faster |
| `diff HEAD~3 HEAD` | **7.7 ms** | 9.3 ms | 8.1 ms | – | – | 13 MB, 13 MB | 1.1x faster |
| `log --oneline -20` | **1.3 ms** | 2.1 ms | 1.8 ms | – | 260 ms | 6 MB, 8 MB | 1.5x faster |
| `log --oneline -20 -- FOLDER` ¹ | 49.0 ms | **44.7 ms** | 48.8 ms | – | – | 46 MB, 47 MB | 1.1x slower, git 2.47.3 |
| `log -3 --stat` ¹ | 8.4 ms | 6.9 ms | **6.3 ms** | – | – | 12 MB, 13 MB | 1.3x slower, git 2.98.0 |
| `show HEAD` | **3.0 ms** | 4.3 ms | 3.3 ms | – | – | 9 MB, 10 MB | 1.1x faster |
| `show HEAD:FILE` | **0.7 ms** | 1.1 ms | 1.1 ms | 3.0 ms | – | 4 MB, 7 MB | 1.6x faster |
| `grep -n WORD` | **73.5 ms** | 339 ms | 316 ms | – | – | 84 MB, 80 MB | 4.3x faster |
| `blame FILE` ¹ | 350 ms | 365 ms | **360 ms** | 477 ms | 8.50 s | 217 MB, 218 MB | level |
| `ls-files` | **9.5 ms** | 11.4 ms | 10.5 ms | 39.8 ms | 48.2 ms | 16 MB, 18 MB | 1.1x faster |
| `rev-parse HEAD` | **0.8 ms** | 1.2 ms | 1.3 ms | 3.4 ms | – | 3 MB, 5 MB | 1.4x faster |
| `diff --cached` | 5.8 ms | 6.8 ms | **5.8 ms** | – | – | 20 MB, 19 MB | level |
| `branch --show-current` | **0.7 ms** | 1.2 ms | 1.1 ms | – | – | 3 MB, 5 MB | 1.7x faster |
| `diff --raw HEAD~3 HEAD` | **2.5 ms** | 2.8 ms | 2.6 ms | 13.2 ms | – | 13 MB, 11 MB | level |

### t3code in 258 packs, 252 worktrees

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | Memory: bit, git 2.98.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---:|---|
| `status --short` | **37.6 ms** | 81.2 ms | 75.5 ms | 97.0 ms | 235 ms | 19 MB, 26 MB | 2.0x faster |
| `status` | **31.7 ms** | 71.3 ms | 71.0 ms | – | – | 19 MB, 26 MB | 2.2x faster |
| `diff` | **14.8 ms** | 18.3 ms | 18.5 ms | – | 190 ms | 24 MB, 24 MB | 1.2x faster |
| `diff HEAD~3 HEAD` | **8.7 ms** | 10.2 ms | 9.9 ms | – | – | 15 MB, 18 MB | 1.1x faster |
| `log --oneline -20` | **3.4 ms** | 4.2 ms | 3.8 ms | – | 265 ms | 12 MB, 14 MB | 1.1x faster |
| `log --oneline -20 -- FOLDER` ¹ | 49.0 ms | **48.1 ms** | 48.6 ms | – | – | 78 MB, 78 MB | level |
| `log -3 --stat` ¹ | 9.4 ms | 9.6 ms | **9.1 ms** | – | – | 11 MB, 11 MB | level |
| `show HEAD` | 7.0 ms | 8.8 ms | **6.8 ms** | – | – | 13 MB, 14 MB | level |
| `show HEAD:FILE` | **1.7 ms** | 4.0 ms | 4.0 ms | 8.5 ms | – | 6 MB, 12 MB | 2.4x faster |
| `grep -n WORD` | **61.5 ms** | 289 ms | 306 ms | – | – | 78 MB, 78 MB | 4.7x faster |
| `blame FILE` ¹ | 405 ms | 465 ms | **403 ms** | 553 ms | 9.02 s | 554 MB, 555 MB | level |
| `ls-files` | **9.9 ms** | 12.8 ms | 10.7 ms | 51.0 ms | 60.6 ms | 16 MB, 19 MB | 1.1x faster |
| `rev-parse HEAD` | **0.9 ms** | 1.6 ms | 1.4 ms | 8.3 ms | – | 3 MB, 5 MB | 1.5x faster |
| `diff --cached` | **8.8 ms** | 9.7 ms | 10.5 ms | – | – | 21 MB, 21 MB | 1.1x faster |
| `branch --show-current` | **0.7 ms** | 1.4 ms | 1.2 ms | – | – | 3 MB, 5 MB | 1.8x faster |
| `diff --raw HEAD~3 HEAD` | **4.8 ms** | 6.4 ms | 5.9 ms | 20.9 ms | – | 14 MB, 16 MB | 1.2x faster |

### Linux, 98,139 files

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | Memory: bit, git 2.98.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 118 ms | 114 ms | **113 ms** | 163 ms | 383 ms | 31 MB, 31 MB | level |
| `status` ¹ | 123 ms | **123 ms** | 128 ms | – | – | 30 MB, 31 MB | level |
| `diff` ¹ | 30.7 ms | 28.8 ms | **28.6 ms** | – | 307 ms | 31 MB, 31 MB | 1.1x slower, git 2.98.0 |
| `diff HEAD~3 HEAD` ¹ | 120 ms | 121 ms | **105 ms** | – | – | 231 MB, 233 MB | 1.1x slower, git 2.98.0 |
| `log --oneline -20` | **2.4 ms** | 3.1 ms | 3.1 ms | – | 20 s | 18 MB, 24 MB | 1.3x faster |
| `log --oneline -20 -- FOLDER` ¹ | 16.5 ms | 20.2 ms | **19.5 ms** | – | – | 188 MB, 189 MB | 1.2x faster |
| `log -3 --stat` ¹ | 2.1 ms | 2.1 ms | **1.9 ms** | – | – | 8 MB, 9 MB | 1.1x slower, git 2.98.0 |
| `show HEAD` ¹ | 494 ms | **480 ms** | 486 ms | – | – | 545 MB, 544 MB | level |
| `show HEAD:FILE` | **1.2 ms** | 2.6 ms | 2.6 ms | 25.4 ms | – | 4 MB, 8 MB | 2.3x faster |
| `grep -n WORD` ¹ | 735 ms | **704 ms** | 712 ms | – | – | 151 MB, 151 MB | level |
| `blame FILE` ¹ | 1.62 s | 1.63 s | **1.62 s** | 1.91 s | 20 s | 1.7 GB, 1.7 GB | level |
| `ls-files` | **14.4 ms** | 17.5 ms | 17.6 ms | 56.9 ms | 71.0 ms | 28 MB, 31 MB | 1.2x faster |
| `rev-parse HEAD` | **1.1 ms** | 1.5 ms | 1.8 ms | 26.5 ms | – | 3 MB, 5 MB | 1.4x faster |
| `diff --cached` ¹ | 10.3 ms | 9.4 ms | **9.0 ms** | – | – | 31 MB, 32 MB | 1.2x slower, git 2.98.0 |
| `branch --show-current` | **0.7 ms** | 1.1 ms | 1.0 ms | – | – | 3 MB, 5 MB | 1.3x faster |
| `diff --raw HEAD~3 HEAD` ¹ | 16.6 ms | **13.0 ms** | 14.6 ms | 58.1 ms | – | 171 MB, 171 MB | 1.3x slower, git 2.47.3 |

### jq, 440 files, with git’s caches on

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | Memory: bit, git 2.98.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 3.1 ms | **2.5 ms** | 3.5 ms | 8.5 ms | 19.0 ms | 6 MB, 7 MB | 1.2x slower, git 2.47.3 |
| `status` ¹ | 2.5 ms | **2.2 ms** | 3.1 ms | – | – | 6 MB, 7 MB | 1.2x slower, git 2.47.3 |
| `diff` ¹ | 2.4 ms | **1.9 ms** | 2.9 ms | – | 17.9 ms | 5 MB, 6 MB | 1.3x slower, git 2.47.3 |
| `diff HEAD~3 HEAD` ¹ | 7.7 ms | 6.8 ms | **6.4 ms** | – | – | 8 MB, 8 MB | 1.2x slower, git 2.98.0 |
| `log --oneline -20` ¹ | 2.3 ms | 2.0 ms | **1.9 ms** | – | 15.8 ms | 6 MB, 7 MB | 1.2x slower, git 2.98.0 |
| `log --oneline -20 -- FOLDER` ¹ | 2.1 ms | 2.1 ms | **1.6 ms** | – | – | 6 MB, 7 MB | 1.3x slower, git 2.98.0 |
| `log -3 --stat` ¹ | 7.0 ms | 7.0 ms | **5.7 ms** | – | – | 8 MB, 9 MB | 1.2x slower, git 2.98.0 |
| `show HEAD` ¹ | 5.8 ms | 5.4 ms | **4.9 ms** | – | – | 8 MB, 8 MB | 1.2x slower, git 2.98.0 |
| `show HEAD:FILE` | **1.0 ms** | 1.6 ms | 1.1 ms | 2.2 ms | – | 4 MB, 6 MB | 1.1x faster |
| `grep -n WORD` | **4.3 ms** | 6.7 ms | 7.5 ms | – | – | 6 MB, 8 MB | 1.6x faster |
| `blame FILE` ¹ | 19.8 ms | 18.2 ms | **17.4 ms** | 29.5 ms | 187 ms | 15 MB, 15 MB | 1.1x slower, git 2.98.0 |
| `ls-files` | **0.7 ms** | 1.1 ms | 1.7 ms | 3.2 ms | 14.1 ms | 3 MB, 5 MB | 1.5x faster |
| `rev-parse HEAD` | **0.6 ms** | 1.1 ms | 1.0 ms | 3.0 ms | – | 3 MB, 5 MB | 1.8x faster |
| `diff --cached` ¹ | 2.1 ms | **1.5 ms** | 2.1 ms | – | – | 6 MB, 7 MB | 1.4x slower, git 2.47.3 |
| `branch --show-current` | **0.5 ms** | 0.8 ms | 0.8 ms | – | – | 3 MB, 5 MB | 1.5x faster |
| `diff --raw HEAD~3 HEAD` ¹ | 1.8 ms | **1.3 ms** | 1.5 ms | 3.6 ms | – | 6 MB, 7 MB | 1.4x slower, git 2.47.3 |

### vite, 3,072 files, with git’s caches on

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | Memory: bit, git 2.98.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 5.9 ms | 4.9 ms | **4.8 ms** | 13.6 ms | 35.2 ms | 8 MB, 9 MB | 1.2x slower, git 2.98.0 |
| `status` ¹ | 5.0 ms | 5.8 ms | **4.2 ms** | – | – | 8 MB, 9 MB | 1.2x slower, git 2.98.0 |
| `diff` ¹ | 4.6 ms | 4.3 ms | **3.9 ms** | – | 31.9 ms | 6 MB, 7 MB | 1.2x slower, git 2.98.0 |
| `diff HEAD~3 HEAD` ¹ | 7.7 ms | 7.0 ms | **5.6 ms** | – | – | 11 MB, 11 MB | 1.4x slower, git 2.98.0 |
| `log --oneline -20` | **1.1 ms** | 1.8 ms | 1.8 ms | – | 18.4 ms | 6 MB, 9 MB | 1.7x faster |
| `log --oneline -20 -- FOLDER` ¹ | 3.4 ms | 2.6 ms | **2.6 ms** | – | – | 11 MB, 11 MB | 1.3x slower, git 2.98.0 |
| `log -3 --stat` ¹ | 8.5 ms | 8.8 ms | **7.5 ms** | – | – | 11 MB, 12 MB | 1.1x slower, git 2.98.0 |
| `show HEAD` | **2.3 ms** | 3.2 ms | 3.2 ms | – | – | 6 MB, 9 MB | 1.4x faster |
| `show HEAD:FILE` | **1.1 ms** | 2.1 ms | 1.8 ms | 3.6 ms | – | 4 MB, 7 MB | 1.6x faster |
| `grep -n WORD` | **8.4 ms** | 28.8 ms | 30.6 ms | – | – | 13 MB, 12 MB | 3.4x faster |
| `blame FILE` ¹ | 69.8 ms | **68.6 ms** | 79.6 ms | 199 ms | 1.48 s | 48 MB, 50 MB | level |
| `ls-files` | **1.3 ms** | 2.2 ms | 2.7 ms | 6.2 ms | 17.9 ms | 4 MB, 6 MB | 1.7x faster |
| `rev-parse HEAD` | **0.8 ms** | 1.1 ms | 1.1 ms | 3.5 ms | – | 3 MB, 5 MB | 1.5x faster |
| `diff --cached` ¹ | 2.5 ms | **2.2 ms** | 2.5 ms | – | – | 8 MB, 9 MB | 1.1x slower, git 2.47.3 |
| `branch --show-current` | **0.5 ms** | 0.9 ms | 0.9 ms | – | – | 3 MB, 5 MB | 1.6x faster |
| `diff --raw HEAD~3 HEAD` ¹ | 2.3 ms | **1.8 ms** | 2.2 ms | 4.4 ms | – | 9 MB, 10 MB | 1.3x slower, git 2.47.3 |

### t3code, 41,216 files, with git’s caches on

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | Memory: bit, git 2.98.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 30.7 ms | 31.1 ms | **30.9 ms** | 73.1 ms | 216 ms | 19 MB, 20 MB | level |
| `status` ¹ | 28.1 ms | **29.8 ms** | 30.9 ms | – | – | 19 MB, 20 MB | 1.1x faster |
| `diff` ¹ | 13.5 ms | **12.2 ms** | 13.9 ms | – | 177 ms | 19 MB, 20 MB | 1.1x slower, git 2.47.3 |
| `diff HEAD~3 HEAD` ¹ | 7.8 ms | 7.5 ms | **6.5 ms** | – | – | 14 MB, 14 MB | 1.2x slower, git 2.98.0 |
| `log --oneline -20` ¹ | 3.1 ms | 2.5 ms | **2.2 ms** | – | 22.2 ms | 10 MB, 10 MB | 1.4x slower, git 2.98.0 |
| `log --oneline -20 -- FOLDER` ¹ | 8.7 ms | 8.6 ms | **7.8 ms** | – | – | 30 MB, 30 MB | 1.1x slower, git 2.98.0 |
| `log -3 --stat` ¹ | 7.7 ms | 7.6 ms | **6.5 ms** | – | – | 14 MB, 15 MB | 1.2x slower, git 2.98.0 |
| `show HEAD` ¹ | 5.2 ms | **4.3 ms** | 4.5 ms | – | – | 11 MB, 12 MB | 1.2x slower, git 2.47.3 |
| `show HEAD:FILE` | **0.9 ms** | 1.4 ms | 1.5 ms | 3.1 ms | – | 4 MB, 7 MB | 1.6x faster |
| `grep -n WORD` | **80.2 ms** | 300 ms | 298 ms | – | – | 76 MB, 80 MB | 3.7x faster |
| `blame FILE` ¹ | 60.7 ms | 64.9 ms | **63.7 ms** | 360 ms | 8.01 s | 109 MB, 110 MB | 1.1x faster |
| `ls-files` | **8.0 ms** | 10.4 ms | 10.9 ms | 35.8 ms | 44.0 ms | 16 MB, 20 MB | 1.3x faster |
| `rev-parse HEAD` | **0.6 ms** | 1.0 ms | 1.2 ms | 3.1 ms | – | 3 MB, 5 MB | 1.6x faster |
| `diff --cached` ¹ | 6.1 ms | **6.1 ms** | 6.7 ms | – | – | 21 MB, 21 MB | level |
| `branch --show-current` | **0.6 ms** | 0.9 ms | 0.8 ms | – | – | 3 MB, 5 MB | 1.3x faster |
| `diff --raw HEAD~3 HEAD` ¹ | 2.3 ms | **2.2 ms** | 2.2 ms | 12.2 ms | – | 11 MB, 12 MB | level |

### t3code in 258 packs, 252 worktrees, with git’s caches on

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | Memory: bit, git 2.98.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 30.6 ms | 33.4 ms | **32.0 ms** | 85.8 ms | 217 ms | 20 MB, 20 MB | level |
| `status` ¹ | 29.0 ms | **29.4 ms** | 30.6 ms | – | – | 20 MB, 20 MB | level |
| `diff` ¹ | 13.2 ms | **12.1 ms** | 14.1 ms | – | 165 ms | 19 MB, 20 MB | 1.1x slower, git 2.47.3 |
| `diff HEAD~3 HEAD` ¹ | 8.2 ms | 7.5 ms | **7.5 ms** | – | – | 14 MB, 14 MB | 1.1x slower, git 2.98.0 |
| `log --oneline -20` | **1.8 ms** | 2.4 ms | 2.5 ms | – | 20.3 ms | 7 MB, 10 MB | 1.3x faster |
| `log --oneline -20 -- FOLDER` ¹ | 6.7 ms | **5.7 ms** | 6.7 ms | – | – | 27 MB, 28 MB | 1.2x slower, git 2.47.3 |
| `log -3 --stat` ¹ | 7.5 ms | 6.8 ms | **6.5 ms** | – | – | 14 MB, 15 MB | 1.2x slower, git 2.98.0 |
| `show HEAD` | **4.1 ms** | 4.6 ms | 5.6 ms | – | – | 10 MB, 12 MB | 1.1x faster |
| `show HEAD:FILE` | **1.1 ms** | 2.1 ms | 2.0 ms | 7.6 ms | – | 5 MB, 7 MB | 1.7x faster |
| `grep -n WORD` | **83.7 ms** | 319 ms | 315 ms | – | – | 89 MB, 78 MB | 3.8x faster |
| `blame FILE` ¹ | 59.1 ms | **58.1 ms** | 58.8 ms | 329 ms | 7.68 s | 344 MB, 345 MB | level |
| `ls-files` | **6.9 ms** | 10.2 ms | 9.9 ms | 35.3 ms | 41.9 ms | 16 MB, 20 MB | 1.4x faster |
| `rev-parse HEAD` | **0.8 ms** | 0.8 ms | 0.8 ms | 5.0 ms | – | 4 MB, 5 MB | level |
| `diff --cached` ¹ | 5.6 ms | **5.6 ms** | 6.2 ms | – | – | 21 MB, 22 MB | level |
| `branch --show-current` | **0.4 ms** | 0.7 ms | 0.7 ms | – | – | 3 MB, 5 MB | 1.7x faster |
| `diff --raw HEAD~3 HEAD` ¹ | 3.6 ms | **2.5 ms** | 3.9 ms | 16.4 ms | – | 11 MB, 12 MB | 1.4x slower, git 2.47.3 |

### Linux, 98,139 files, with git’s caches on

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | Memory: bit, git 2.98.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 45.4 ms | 45.8 ms | **29.2 ms** | 118 ms | 347 ms | 37 MB, 38 MB | 1.6x slower, git 2.98.0 |
| `status` ¹ | 45.6 ms | 44.4 ms | **27.4 ms** | – | – | 37 MB, 38 MB | 1.7x slower, git 2.98.0 |
| `diff` ¹ | 22.9 ms | 20.9 ms | **9.6 ms** | – | 293 ms | 32 MB, 32 MB | 2.4x slower, git 2.98.0 |
| `diff HEAD~3 HEAD` ¹ | 104 ms | 102 ms | **93.0 ms** | – | – | 463 MB, 465 MB | 1.1x slower, git 2.98.0 |
| `log --oneline -20` ¹ | 4.2 ms | 3.9 ms | **3.2 ms** | – | 1.57 s | 86 MB, 88 MB | 1.3x slower, git 2.98.0 |
| `log --oneline -20 -- FOLDER` ¹ | 6.9 ms | **6.3 ms** | 6.8 ms | – | – | 295 MB, 296 MB | 1.1x slower, git 2.47.3 |
| `log -3 --stat` ¹ | 2.4 ms | 3.1 ms | **1.9 ms** | – | – | 33 MB, 34 MB | 1.3x slower, git 2.98.0 |
| `show HEAD` ¹ | 425 ms | **428 ms** | 438 ms | – | – | 816 MB, 816 MB | level |
| `show HEAD:FILE` | **0.7 ms** | 2.0 ms | 1.7 ms | 3.3 ms | – | 9 MB, 14 MB | 2.2x faster |
| `grep -n WORD` ¹ | 684 ms | 652 ms | **640 ms** | – | – | 153 MB, 148 MB | 1.1x slower, git 2.98.0 |
| `blame FILE` ¹ | 568 ms | 566 ms | **522 ms** | 1.28 s | 20 s | 1.9 GB, 1.9 GB | 1.1x slower, git 2.98.0 |
| `ls-files` | **13.4 ms** | 14.5 ms | 14.0 ms | 53.8 ms | 64.4 ms | 29 MB, 32 MB | level |
| `rev-parse HEAD` | **0.5 ms** | 0.8 ms | 0.7 ms | 2.3 ms | – | 3 MB, 5 MB | 1.6x faster |
| `diff --cached` ¹ | 6.1 ms | **5.2 ms** | 6.8 ms | – | – | 36 MB, 37 MB | 1.2x slower, git 2.47.3 |
| `branch --show-current` | **0.4 ms** | 0.8 ms | 0.8 ms | – | – | 3 MB, 5 MB | 1.8x faster |
| `diff --raw HEAD~3 HEAD` ¹ | 8.4 ms | 8.1 ms | **7.9 ms** | 26.9 ms | – | 369 MB, 370 MB | 1.1x slower, git 2.98.0 |

### GitHub CLI (second set)

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 5.2 ms | 5.2 ms | **5.1 ms** | 7.3 ms | 21.6 ms | level |
| `status` ¹ | 5.6 ms | 5.3 ms | **5.2 ms** | – | – | 1.1x slower, git 2.98.0 |
| `diff` ¹ | 2.2 ms | 2.0 ms | **1.9 ms** | – | 19.1 ms | 1.2x slower, git 2.98.0 |
| `diff HEAD~3 HEAD` | **1.3 ms** | 2.0 ms | 1.8 ms | – | – | 1.3x faster |
| `log --oneline -20` | **0.8 ms** | 1.3 ms | 1.3 ms | – | – | 1.6x faster |
| `log --oneline -20 -- FOLDER` ¹ | 4.9 ms | **4.6 ms** | 4.7 ms | – | – | level |
| `log -3 --stat` ¹ | 3.0 ms | 2.8 ms | **2.6 ms** | – | – | 1.2x slower, git 2.98.0 |
| `show HEAD` ¹ | 2.1 ms | 1.5 ms | **1.5 ms** | – | – | 1.4x slower, git 2.98.0 |
| `show HEAD:FILE` | **0.5 ms** | 0.9 ms | 0.9 ms | 1.9 ms | – | 1.8x faster |
| `grep -n WORD` | **9.5 ms** | 15.7 ms | 15.2 ms | – | – | 1.6x faster |
| `blame FILE` ¹ | 40.2 ms | 40.8 ms | **39.3 ms** | 55.4 ms | 231 ms | level |
| `ls-files` | **0.5 ms** | 1.1 ms | 1.0 ms | 2.9 ms | 14.1 ms | 1.9x faster |
| `rev-parse HEAD` | **0.4 ms** | 0.8 ms | 0.7 ms | 1.9 ms | – | 1.9x faster |
| `diff --cached` | **1.7 ms** | 2.4 ms | 2.3 ms | – | – | 1.4x faster |
| `branch --show-current` | **0.3 ms** | 0.7 ms | 0.7 ms | – | – | 2.3x faster |

### GitHub CLI, with git’s caches on (second set)

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 3.8 ms | 3.0 ms | **2.9 ms** | 9.1 ms | 22.5 ms | 1.3x slower, git 2.98.0 |
| `status` ¹ | 3.1 ms | 3.0 ms | **2.5 ms** | – | – | 1.3x slower, git 2.98.0 |
| `diff` ¹ | 2.6 ms | 2.3 ms | **2.0 ms** | – | 20.8 ms | 1.3x slower, git 2.98.0 |
| `diff HEAD~3 HEAD` ¹ | 2.2 ms | 2.1 ms | **1.9 ms** | – | – | 1.2x slower, git 2.98.0 |
| `log --oneline -20` | **0.8 ms** | 1.5 ms | 1.6 ms | – | – | 1.9x faster |
| `log --oneline -20 -- FOLDER` ¹ | 2.2 ms | 2.0 ms | **1.9 ms** | – | – | 1.1x slower, git 2.98.0 |
| `log -3 --stat` ¹ | 3.2 ms | 3.2 ms | **2.9 ms** | – | – | 1.1x slower, git 2.98.0 |
| `show HEAD` ¹ | 2.4 ms | 1.8 ms | **1.6 ms** | – | – | 1.4x slower, git 2.98.0 |
| `show HEAD:FILE` | **0.5 ms** | 1.3 ms | 1.0 ms | 1.9 ms | – | 2.1x faster |
| `grep -n WORD` | **10.2 ms** | 16.2 ms | 17.0 ms | – | – | 1.6x faster |
| `blame FILE` ¹ | 12.0 ms | **12.0 ms** | 12.2 ms | 35.1 ms | 256 ms | level |
| `ls-files` | **0.6 ms** | 1.2 ms | 1.4 ms | 3.2 ms | 14.1 ms | 2.0x faster |
| `rev-parse HEAD` | **0.5 ms** | 0.8 ms | 0.7 ms | 1.9 ms | – | 1.3x faster |
| `diff --cached` ¹ | 1.6 ms | **1.6 ms** | 2.0 ms | – | – | level |
| `branch --show-current` | **0.3 ms** | 0.7 ms | 0.7 ms | – | – | 2.1x faster |

### git (second set)

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 7.9 ms | 7.7 ms | **7.7 ms** | 11.3 ms | 31.1 ms | level |
| `status` ¹ | 7.1 ms | **7.1 ms** | 7.2 ms | – | – | level |
| `diff` ¹ | 4.1 ms | 4.0 ms | **3.7 ms** | – | 28.3 ms | 1.1x slower, git 2.98.0 |
| `diff HEAD~3 HEAD` ¹ | 2.0 ms | 1.7 ms | **1.7 ms** | – | – | 1.2x slower, git 2.98.0 |
| `log --oneline -20` ¹ | 2.8 ms | 1.5 ms | **1.4 ms** | – | – | 2.0x slower, git 2.98.0 |
| `log --oneline -20 -- FOLDER` ¹ | 4.3 ms | 4.1 ms | **3.9 ms** | – | – | 1.1x slower, git 2.98.0 |
| `log -3 --stat` ¹ | 2.4 ms | 2.2 ms | **1.9 ms** | – | – | 1.3x slower, git 2.98.0 |
| `show HEAD` ¹ | 1.9 ms | 2.1 ms | **1.7 ms** | – | – | 1.1x slower, git 2.98.0 |
| `show HEAD:FILE` | **0.8 ms** | 1.6 ms | 1.5 ms | 2.7 ms | – | 2.0x faster |
| `grep -n WORD` ¹ | 38.9 ms | 41.2 ms | **38.0 ms** | – | – | level |
| `blame FILE` ¹ | 915 ms | 882 ms | **801 ms** | 1.47 s | 20 s | 1.1x slower, git 2.98.0 |
| `ls-files` | **1.3 ms** | 2.0 ms | 1.8 ms | 6.2 ms | 19.3 ms | 1.4x faster |
| `rev-parse HEAD` | **0.4 ms** | 0.9 ms | 1.3 ms | 2.6 ms | – | 2.1x faster |
| `diff --cached` ¹ | 4.1 ms | **3.9 ms** | 3.9 ms | – | – | 1.1x slower, git 2.47.3 |
| `branch --show-current` | **0.4 ms** | 0.8 ms | 0.7 ms | – | – | 1.7x faster |

### git, with git’s caches on (second set)

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 4.4 ms | **4.1 ms** | 4.8 ms | 12.3 ms | 32.1 ms | 1.1x slower, git 2.47.3 |
| `status` ¹ | 4.1 ms | **3.9 ms** | 4.2 ms | – | – | 1.1x slower, git 2.47.3 |
| `diff` ¹ | 4.2 ms | **4.2 ms** | 4.4 ms | – | 29.6 ms | level |
| `diff HEAD~3 HEAD` ¹ | 2.3 ms | 2.4 ms | **1.8 ms** | – | – | 1.3x slower, git 2.98.0 |
| `log --oneline -20` ¹ | 2.3 ms | 2.3 ms | **1.8 ms** | – | – | 1.2x slower, git 2.98.0 |
| `log --oneline -20 -- FOLDER` ¹ | 4.3 ms | 3.8 ms | **3.5 ms** | – | – | 1.2x slower, git 2.98.0 |
| `log -3 --stat` ¹ | 2.6 ms | 2.5 ms | **2.2 ms** | – | – | 1.2x slower, git 2.98.0 |
| `show HEAD` ¹ | 2.3 ms | **2.0 ms** | 2.2 ms | – | – | 1.1x slower, git 2.47.3 |
| `show HEAD:FILE` | **0.9 ms** | 2.0 ms | 1.8 ms | 3.1 ms | – | 2.0x faster |
| `grep -n WORD` ¹ | 33.5 ms | **33.7 ms** | 34.4 ms | – | – | level |
| `blame FILE` ¹ | 640 ms | 637 ms | **492 ms** | 1.20 s | 20 s | 1.3x slower, git 2.98.0 |
| `ls-files` | **1.1 ms** | 1.8 ms | 2.4 ms | 5.4 ms | 17.5 ms | 1.6x faster |
| `rev-parse HEAD` | **0.4 ms** | 0.8 ms | 1.7 ms | 2.6 ms | – | 2.0x faster |
| `diff --cached` ¹ | 3.0 ms | **2.3 ms** | 2.5 ms | – | – | 1.3x slower, git 2.47.3 |
| `branch --show-current` | **0.4 ms** | 0.9 ms | 0.8 ms | – | – | 1.8x faster |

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
test/numbers.py 11 --rival git-2.98=/opt/git-2.98.0/bin/git                  # everyday commands
test/gc/mkcase.py; test/gc/mkpartial.py                                      # the clones for gc, in ~/bit-case
```
