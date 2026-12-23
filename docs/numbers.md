# Numbers

Everything the [README](../README.md) quotes, and all the rest. `test/page.py` writes this page from [results](results).

- **The machine:** a virtual one with 16 cores of an AMD EPYC and 31 GB of memory, Linux 7.0. Two more of the same size for the everyday commands and for `gc`.
- **The programs:** git 2.47.3; git 2.98.0, built with `-O3` for x86-64-v3 for the reading commands and with `-O2` for the others; gitoxide 0.62.0, its authors' binary; libgit2 2.0.0 through its own example program `lg2`. jj, Sapling and Game of Trees follow.
- **How:** all programs in turn on the same files, with a warm page cache. Times are medians of up to 11 runs; the reading commands were measured in two passes, shown as their mean. bit's output had to be the same as git 2.47.3's, byte for byte, and was in every row. gitoxide and libgit2 print in their own form, so they are compared by work, not by bytes.
- **Noise:** two passes of one build differ by 12% in the middle row and by up to 53% in the worst. A row counts as ahead or behind only when the difference is larger than its own noise.
- **bit's build:** the reading commands were measured with the code just before this one; nothing in how they read has changed since. Their memory hasn't been measured yet.
- ¹ bit hands the call to git 2.47.3, so the time is git's plus the detour, about half a millisecond.

## Reading

Fastest of all in 70 of 150 rows, level in 53, behind in 27. For 60 more rows in two repositories that nobody looks at while making bit faster: ahead in 22, level in 17, behind in 21.

### jq, 440 files

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 2.6 ms | 2.4 ms | **2.2 ms** | 6.8 ms | 16.1 ms | 1.2x slower, git 2.98.0 |
| `status` ¹ | 2.7 ms | **2.7 ms** | 2.8 ms | – | – | level |
| `diff` ¹ | 1.9 ms | 1.7 ms | **1.7 ms** | – | 17.8 ms | 1.1x slower, git 2.98.0 |
| `diff HEAD~3 HEAD` | **4.8 ms** | 6.7 ms | 5.8 ms | – | – | 1.2x faster |
| `log --oneline -20` | **0.8 ms** | 1.5 ms | 1.7 ms | – | 26.8 ms | 1.7x faster |
| `log --oneline -20 -- FOLDER` ¹ | 2.1 ms | **1.6 ms** | 1.9 ms | – | – | 1.4x slower, git 2.47.3 |
| `log -3 --stat` ¹ | 6.2 ms | 6.5 ms | **5.9 ms** | – | – | 1.1x slower, git 2.98.0 |
| `show HEAD` | **4.0 ms** | 6.2 ms | 6.0 ms | – | – | 1.5x faster |
| `show HEAD:FILE` | **0.5 ms** | 1.2 ms | 1.1 ms | 2.5 ms | – | 2.1x faster |
| `grep -n WORD` | **3.1 ms** | 5.5 ms | 5.2 ms | – | – | 1.6x faster |
| `blame FILE` ¹ | 30.9 ms | 31.1 ms | **28.8 ms** | 35.2 ms | 184 ms | 1.1x slower, git 2.98.0 |
| `ls-files` | **0.5 ms** | 1.4 ms | 1.1 ms | 3.1 ms | 16.1 ms | 2.2x faster |
| `rev-parse HEAD` | **0.5 ms** | 0.9 ms | 0.9 ms | 2.7 ms | – | 1.8x faster |
| `diff --cached` | **1.1 ms** | 2.2 ms | 1.7 ms | – | – | 1.5x faster |
| `branch --show-current` | **0.4 ms** | 0.8 ms | 1.0 ms | – | – | 1.9x faster |

### jq, 440 files, with git’s caches on

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 2.8 ms | **2.4 ms** | 3.1 ms | 7.9 ms | 18.9 ms | 1.2x slower, git 2.47.3 |
| `status` ¹ | 2.1 ms | **1.9 ms** | 2.3 ms | – | – | 1.1x slower, git 2.47.3 |
| `diff` ¹ | 1.5 ms | **1.4 ms** | 1.9 ms | – | 16.5 ms | 1.1x slower, git 2.47.3 |
| `diff HEAD~3 HEAD` ¹ | 6.8 ms | 7.1 ms | **6.3 ms** | – | – | 1.1x slower, git 2.98.0 |
| `log --oneline -20` ¹ | 2.1 ms | **1.5 ms** | 1.8 ms | – | 15.3 ms | 1.4x slower, git 2.47.3 |
| `log --oneline -20 -- FOLDER` ¹ | 1.8 ms | 2.2 ms | **1.6 ms** | – | – | 1.1x slower, git 2.98.0 |
| `log -3 --stat` ¹ | 7.0 ms | 6.3 ms | **5.6 ms** | – | – | 1.2x slower, git 2.98.0 |
| `show HEAD` ¹ | 6.4 ms | 5.7 ms | **5.1 ms** | – | – | 1.3x slower, git 2.98.0 |
| `show HEAD:FILE` | **0.6 ms** | 1.3 ms | 1.3 ms | 2.7 ms | – | 2.2x faster |
| `grep -n WORD` | **3.5 ms** | 5.6 ms | 5.9 ms | – | – | 1.6x faster |
| `blame FILE` ¹ | 18.4 ms | 17.5 ms | **16.1 ms** | 28.7 ms | 186 ms | 1.1x slower, git 2.98.0 |
| `ls-files` | **0.5 ms** | 1.6 ms | 1.3 ms | 2.9 ms | 13.7 ms | 2.3x faster |
| `rev-parse HEAD` | **0.4 ms** | 0.9 ms | 0.8 ms | 2.6 ms | – | 1.8x faster |
| `diff --cached` ¹ | 1.6 ms | **1.4 ms** | 1.8 ms | – | – | 1.2x slower, git 2.47.3 |
| `branch --show-current` | **0.4 ms** | 1.4 ms | 0.8 ms | – | – | 2.0x faster |

### vite, 3,072 files

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 10.3 ms | **9.8 ms** | 10.3 ms | 12.5 ms | 31.3 ms | level |
| `status` ¹ | 10.5 ms | 10.5 ms | **10.1 ms** | – | – | level |
| `diff` ¹ | 3.7 ms | 3.3 ms | **3.2 ms** | – | 29.5 ms | 1.2x slower, git 2.98.0 |
| `diff HEAD~3 HEAD` | **4.6 ms** | 5.8 ms | 5.9 ms | – | – | 1.2x faster |
| `log --oneline -20` | **0.9 ms** | 1.8 ms | 1.9 ms | – | 88.2 ms | 1.9x faster |
| `log --oneline -20 -- FOLDER` ¹ | 3.7 ms | 3.8 ms | **3.4 ms** | – | – | 1.1x slower, git 2.98.0 |
| `log -3 --stat` ¹ | 5.9 ms | 5.8 ms | **5.1 ms** | – | – | 1.2x slower, git 2.98.0 |
| `show HEAD` | **1.7 ms** | 2.3 ms | 2.1 ms | – | – | 1.3x faster |
| `show HEAD:FILE` | **0.6 ms** | 1.4 ms | 1.2 ms | 2.5 ms | – | 2.0x faster |
| `grep -n WORD` | **6.3 ms** | 23.0 ms | 22.8 ms | – | – | 3.6x faster |
| `blame FILE` ¹ | 143 ms | **142 ms** | 152 ms | 203 ms | 1.31 s | level |
| `ls-files` | **1.2 ms** | 2.1 ms | 1.8 ms | 5.8 ms | 17.3 ms | 1.5x faster |
| `rev-parse HEAD` | **0.5 ms** | 1.1 ms | 1.1 ms | 3.3 ms | – | 2.1x faster |
| `diff --cached` | **3.2 ms** | 4.9 ms | 4.7 ms | – | – | 1.5x faster |
| `branch --show-current` | **0.4 ms** | 0.9 ms | 1.0 ms | – | – | 2.2x faster |

### vite, 3,072 files, with git’s caches on

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 5.3 ms | 5.6 ms | **4.8 ms** | 13.8 ms | 34.3 ms | 1.1x slower, git 2.98.0 |
| `status` ¹ | 5.4 ms | 4.8 ms | **4.0 ms** | – | – | 1.3x slower, git 2.98.0 |
| `diff` ¹ | 3.8 ms | 3.6 ms | **3.2 ms** | – | 29.6 ms | 1.2x slower, git 2.98.0 |
| `diff HEAD~3 HEAD` ¹ | 6.8 ms | 6.4 ms | **5.6 ms** | – | – | 1.2x slower, git 2.98.0 |
| `log --oneline -20` | **1.2 ms** | 2.2 ms | 1.9 ms | – | 20.8 ms | 1.5x faster |
| `log --oneline -20 -- FOLDER` ¹ | 4.3 ms | 3.5 ms | **3.1 ms** | – | – | 1.4x slower, git 2.98.0 |
| `log -3 --stat` ¹ | 6.7 ms | 6.3 ms | **5.5 ms** | – | – | 1.2x slower, git 2.98.0 |
| `show HEAD` | **1.8 ms** | 3.4 ms | 2.8 ms | – | – | 1.6x faster |
| `show HEAD:FILE` | **0.6 ms** | 1.9 ms | 1.3 ms | 2.8 ms | – | 2.2x faster |
| `grep -n WORD` | **6.7 ms** | 23.4 ms | 24.7 ms | – | – | 3.5x faster |
| `blame FILE` ¹ | 63.2 ms | **62.0 ms** | 75.2 ms | 171 ms | 1.46 s | level |
| `ls-files` | **1.0 ms** | 1.8 ms | 2.4 ms | 5.3 ms | 16.8 ms | 1.8x faster |
| `rev-parse HEAD` | **0.4 ms** | 0.9 ms | 0.9 ms | 2.7 ms | – | 2.0x faster |
| `diff --cached` ¹ | 2.2 ms | **2.0 ms** | 2.4 ms | – | – | 1.1x slower, git 2.47.3 |
| `branch --show-current` | **0.4 ms** | 0.8 ms | 0.8 ms | – | – | 2.0x faster |

### t3code, 41,216 files

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---|
| `status --short` | **28.0 ms** | 61.9 ms | 65.0 ms | 71.2 ms | 212 ms | 2.2x faster |
| `status` | **26.8 ms** | 56.5 ms | 59.3 ms | – | – | 2.1x faster |
| `diff` | **9.4 ms** | 11.7 ms | 11.6 ms | – | 160 ms | 1.2x faster |
| `diff HEAD~3 HEAD` | **4.8 ms** | 6.7 ms | 5.9 ms | – | – | 1.2x faster |
| `log --oneline -20` | **1.0 ms** | 2.0 ms | 2.3 ms | – | 233 ms | 2.1x faster |
| `log --oneline -20 -- FOLDER` ¹ | 41.2 ms | 41.7 ms | **40.2 ms** | – | – | level |
| `log -3 --stat` ¹ | 6.7 ms | 6.4 ms | **5.7 ms** | – | – | 1.2x slower, git 2.98.0 |
| `show HEAD` | **2.9 ms** | 4.3 ms | 3.7 ms | – | – | 1.2x faster |
| `show HEAD:FILE` | **0.8 ms** | 1.9 ms | 1.2 ms | 3.5 ms | – | 1.7x faster |
| `grep -n WORD` | **92.7 ms** | 344 ms | 315 ms | – | – | 3.4x faster |
| `blame FILE` ¹ | 320 ms | **321 ms** | 325 ms | 459 ms | 8.00 s | level |
| `ls-files` | **7.5 ms** | 9.3 ms | 9.8 ms | 34.1 ms | 43.4 ms | 1.2x faster |
| `rev-parse HEAD` | **0.6 ms** | 1.1 ms | 1.1 ms | 3.4 ms | – | 1.7x faster |
| `diff --cached` | **4.7 ms** | 5.5 ms | 5.6 ms | – | – | 1.2x faster |
| `branch --show-current` | **0.4 ms** | 0.9 ms | 0.8 ms | – | – | 2.2x faster |

### t3code, 41,216 files, with git’s caches on

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 27.6 ms | **26.9 ms** | 28.0 ms | 69.5 ms | 205 ms | level |
| `status` ¹ | 26.2 ms | **26.4 ms** | 27.6 ms | – | – | level |
| `diff` ¹ | 10.8 ms | **10.5 ms** | 11.1 ms | – | 156 ms | level |
| `diff HEAD~3 HEAD` ¹ | 6.7 ms | 6.8 ms | **5.8 ms** | – | – | 1.2x slower, git 2.98.0 |
| `log --oneline -20` ¹ | 2.0 ms | **1.6 ms** | 1.9 ms | – | 18.8 ms | 1.3x slower, git 2.47.3 |
| `log --oneline -20 -- FOLDER` ¹ | 5.2 ms | **4.4 ms** | 4.7 ms | – | – | 1.2x slower, git 2.47.3 |
| `log -3 --stat` ¹ | 6.4 ms | 6.1 ms | **6.0 ms** | – | – | 1.1x slower, git 2.98.0 |
| `show HEAD` ¹ | 4.1 ms | 3.7 ms | **3.2 ms** | – | – | 1.3x slower, git 2.98.0 |
| `show HEAD:FILE` | **0.6 ms** | 1.2 ms | 1.2 ms | 2.6 ms | – | 2.1x faster |
| `grep -n WORD` | **65.5 ms** | 288 ms | 292 ms | – | – | 4.4x faster |
| `blame FILE` ¹ | 56.6 ms | **53.3 ms** | 54.4 ms | 345 ms | 7.93 s | 1.1x slower, git 2.47.3 |
| `ls-files` | **6.7 ms** | 9.0 ms | 9.7 ms | 33.3 ms | 41.9 ms | 1.3x faster |
| `rev-parse HEAD` | **0.4 ms** | 0.9 ms | 0.9 ms | 2.6 ms | – | 2.0x faster |
| `diff --cached` ¹ | 5.1 ms | **4.5 ms** | 4.8 ms | – | – | 1.1x slower, git 2.47.3 |
| `branch --show-current` | **0.4 ms** | 0.8 ms | 0.8 ms | – | – | 1.8x faster |

### t3code in 258 packs, 252 worktrees

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---|
| `status --short` | **24.5 ms** | 59.0 ms | 60.3 ms | 68.2 ms | 200 ms | 2.4x faster |
| `status` | **26.4 ms** | 59.0 ms | 61.4 ms | – | – | 2.2x faster |
| `diff` | **11.1 ms** | 13.4 ms | 13.6 ms | – | 155 ms | 1.2x faster |
| `diff HEAD~3 HEAD` | **7.4 ms** | 9.0 ms | 8.3 ms | – | – | 1.1x faster |
| `log --oneline -20` | **4.0 ms** | 4.2 ms | 4.5 ms | – | 228 ms | level |
| `log --oneline -20 -- FOLDER` ¹ | 39.5 ms | 40.1 ms | **38.8 ms** | – | – | level |
| `log -3 --stat` ¹ | 6.7 ms | 6.1 ms | **5.5 ms** | – | – | 1.2x slower, git 2.98.0 |
| `show HEAD` | **5.1 ms** | 5.8 ms | 5.3 ms | – | – | 1.1x faster |
| `show HEAD:FILE` | **1.0 ms** | 3.4 ms | 3.3 ms | 4.7 ms | – | 3.2x faster |
| `grep -n WORD` | **68.0 ms** | 289 ms | 282 ms | – | – | 4.2x faster |
| `blame FILE` ¹ | 345 ms | 325 ms | **324 ms** | 443 ms | 8.28 s | 1.1x slower, git 2.98.0 |
| `ls-files` | **7.0 ms** | 9.2 ms | 9.3 ms | 35.6 ms | 42.3 ms | 1.3x faster |
| `rev-parse HEAD` | **0.4 ms** | 1.0 ms | 0.9 ms | 5.4 ms | – | 2.0x faster |
| `diff --cached` | **7.7 ms** | 8.9 ms | 8.6 ms | – | – | 1.1x faster |
| `branch --show-current` | **0.4 ms** | 1.5 ms | 1.0 ms | – | – | 2.2x faster |

### t3code in 258 packs, 252 worktrees, with git’s caches on

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 30.1 ms | **29.7 ms** | 31.7 ms | 78.1 ms | 209 ms | level |
| `status` ¹ | 29.2 ms | **28.5 ms** | 30.7 ms | – | – | level |
| `diff` ¹ | 12.9 ms | **12.3 ms** | 14.2 ms | – | 173 ms | level |
| `diff HEAD~3 HEAD` ¹ | 7.4 ms | **7.0 ms** | 7.4 ms | – | – | 1.1x slower, git 2.47.3 |
| `log --oneline -20` | **1.4 ms** | 2.1 ms | 3.1 ms | – | 22.1 ms | 1.5x faster |
| `log --oneline -20 -- FOLDER` ¹ | 6.5 ms | **7.3 ms** | 7.4 ms | – | – | 1.1x faster |
| `log -3 --stat` ¹ | 6.5 ms | 6.1 ms | **6.0 ms** | – | – | 1.1x slower, git 2.98.0 |
| `show HEAD` | **3.4 ms** | 4.1 ms | 4.5 ms | – | – | 1.2x faster |
| `show HEAD:FILE` | **0.7 ms** | 2.2 ms | 2.0 ms | 6.0 ms | – | 2.9x faster |
| `grep -n WORD` | **71.4 ms** | 312 ms | 315 ms | – | – | 4.4x faster |
| `blame FILE` ¹ | 59.8 ms | **59.5 ms** | 60.2 ms | 366 ms | 8.02 s | level |
| `ls-files` | **7.4 ms** | 9.6 ms | 10.1 ms | 35.8 ms | 42.5 ms | 1.3x faster |
| `rev-parse HEAD` | **0.6 ms** | 1.1 ms | 1.1 ms | 6.0 ms | – | 1.6x faster |
| `diff --cached` ¹ | 5.5 ms | **5.8 ms** | 7.4 ms | – | – | 1.1x faster |
| `branch --show-current` | **0.4 ms** | 0.9 ms | 0.8 ms | – | – | 2.1x faster |

### Linux, 98,139 files

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 96.0 ms | **98.6 ms** | 102 ms | 143 ms | 380 ms | level |
| `status` ¹ | 99.9 ms | 100 ms | **96.5 ms** | – | – | level |
| `diff` ¹ | 22.1 ms | **21.5 ms** | 22.3 ms | – | 274 ms | level |
| `diff HEAD~3 HEAD` ¹ | 104 ms | 107 ms | **95.1 ms** | – | – | 1.1x slower, git 2.98.0 |
| `log --oneline -20` | **1.7 ms** | 3.0 ms | 3.0 ms | – | 20 s | 1.7x faster |
| `log --oneline -20 -- FOLDER` ¹ | 17.7 ms | 18.2 ms | **18.1 ms** | – | – | level |
| `log -3 --stat` ¹ | 2.2 ms | **1.9 ms** | 1.9 ms | – | – | 1.2x slower, git 2.47.3 |
| `show HEAD` ¹ | 447 ms | **447 ms** | 453 ms | – | – | level |
| `show HEAD:FILE` | **0.8 ms** | 1.9 ms | 1.9 ms | 23.0 ms | – | 2.4x faster |
| `grep -n WORD` ¹ | 688 ms | 759 ms | **717 ms** | – | – | level |
| `blame FILE` ¹ | 1.66 s | 1.71 s | **1.66 s** | 2.06 s | 20 s | level |
| `ls-files` | **11.9 ms** | 14.9 ms | 14.7 ms | 52.4 ms | 63.7 ms | 1.2x faster |
| `rev-parse HEAD` | **0.6 ms** | 1.1 ms | 1.2 ms | 23.5 ms | – | 1.8x faster |
| `diff --cached` ¹ | 9.9 ms | 8.8 ms | **8.6 ms** | – | – | 1.1x slower, git 2.98.0 |
| `branch --show-current` | **0.4 ms** | 1.0 ms | 0.8 ms | – | – | 1.9x faster |

### Linux, 98,139 files, with git’s caches on

| Command | bit | git 2.47.3 | git 2.98.0 | gitoxide 0.62.0 | libgit2 2.0.0 | Against the best other |
|---|---:|---:|---:|---:|---:|---|
| `status --short` ¹ | 42.9 ms | 43.6 ms | **25.6 ms** | 116 ms | 333 ms | 1.7x slower, git 2.98.0 |
| `status` ¹ | 42.4 ms | 42.7 ms | **26.0 ms** | – | – | 1.6x slower, git 2.98.0 |
| `diff` ¹ | 20.5 ms | 19.8 ms | **9.5 ms** | – | 252 ms | 2.2x slower, git 2.98.0 |
| `diff HEAD~3 HEAD` ¹ | 95.2 ms | 93.4 ms | **85.0 ms** | – | – | 1.1x slower, git 2.98.0 |
| `log --oneline -20` ¹ | 4.0 ms | **3.2 ms** | 3.6 ms | – | 1.36 s | 1.3x slower, git 2.47.3 |
| `log --oneline -20 -- FOLDER` ¹ | 7.5 ms | 6.8 ms | **6.0 ms** | – | – | 1.3x slower, git 2.98.0 |
| `log -3 --stat` ¹ | 2.0 ms | 2.5 ms | **1.8 ms** | – | – | 1.1x slower, git 2.98.0 |
| `show HEAD` ¹ | 420 ms | **414 ms** | 432 ms | – | – | level |
| `show HEAD:FILE` | **0.7 ms** | 1.8 ms | 1.7 ms | 2.7 ms | – | 2.4x faster |
| `grep -n WORD` ¹ | 691 ms | **704 ms** | 713 ms | – | – | level |
| `blame FILE` ¹ | 570 ms | 569 ms | **509 ms** | 1.26 s | 20 s | 1.1x slower, git 2.98.0 |
| `ls-files` | **11.6 ms** | 13.3 ms | 13.3 ms | 52.7 ms | 62.2 ms | 1.1x faster |
| `rev-parse HEAD` | **0.4 ms** | 1.0 ms | 0.7 ms | 1.8 ms | – | 2.0x faster |
| `diff --cached` ¹ | 5.8 ms | 6.0 ms | **5.8 ms** | – | – | level |
| `branch --show-current` | **0.3 ms** | 0.8 ms | 0.7 ms | – | – | 2.1x faster |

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
