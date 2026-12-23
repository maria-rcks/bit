# Other people's work

bit is licensed under the GNU General Public License, version 2 only, see [LICENSE](LICENSE). [ORIGINS.md](ORIGINS.md) says which files were read for what.

| What | License | Where |
|---|---|---|
| [git](https://git-scm.com), Linus Torvalds, Junio C Hamano and others | GPL-2.0-only | parts of bit are written after its source |
| git's `xdiff`, Davide Libenzi, Johannes E. Schindelin and others | [LGPL-2.1-or-later](licenses/lgpl-2.1.txt) | `lib/xdiff.blood`, `wlib/xdiff.blood` and `wlib/merge_lines.blood` are ports |
| The histogram diff in it, Google Inc. and the authors of JGit | [Eclipse Distribution License 1.0](licenses/jgit-edl.txt) | `wlib/histogram.blood` is a port |
| [Blood](https://github.com/anomalyco/blood)'s standard library and its packages `git`, `diff` and `regex`, Anomaly | [MIT](licenses/blood-MIT.txt) | fetched when building, and part of the finished program |
| Unicode data in Blood's libraries, Unicode, Inc. | [Unicode License](licenses/unicode.txt) | the same |
| musl | [MIT](licenses/musl-MIT.txt) | linked into the finished program |
