# Other people's work

bit is licensed under the GNU General Public License, version 2 only, see [LICENSE](LICENSE). [ORIGINS.md](ORIGINS.md) says which files were read for what.

| What | License | Where |
|---|---|---|
| [git](https://git-scm.com), Linus Torvalds, Junio C Hamano and others | GPL-2.0-only | parts of bit are written after its source |
| git's `xdiff`, Davide Libenzi, Johannes E. Schindelin and others | [LGPL-2.1-or-later](licenses/lgpl-2.1.txt) | `lib/xdiff.blood` and `lib/merge_lines.blood` are ports |
| The histogram diff in it, Google Inc. and the authors of JGit | [Eclipse Distribution License 1.0](licenses/jgit-edl.txt) | `lib/histogram.blood` is a port |
| [Blood](https://github.com/anomalyco/blood)'s standard library and its packages `git`, `diff` and `regex`, Anomaly | [MIT](licenses/blood-MIT.txt) | fetched when building, and part of the finished program |
| Unicode data in Blood's libraries, Unicode, Inc. | [Unicode License](licenses/unicode.txt) | the same |
| [AWS-LC](https://github.com/aws/aws-lc), Amazon and the authors of BoringSSL and OpenSSL | Apache-2.0 or ISC, and MIT for parts; its LICENSE is in what `tls/build.sh` fetches | fetched when building with `https`, and linked into `git-bit-https` |
| [burl](https://github.com/maria-rcks/burl) and `tls.c` of [bh](https://github.com/maria-rcks/bh) | MIT | `https/` but for `main.blood`, and `tls/` |
| musl | [MIT](licenses/musl-MIT.txt) | linked into the finished program |
