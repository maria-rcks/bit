# Tests

Run them on a machine you can throw away: some fill a disk, kill processes at every system call, or need `sudo`.

```
test/setup.sh   # Ubuntu 24.04: packages, Blood, git 2.47.3 in /opt/git-2.47.3
./build.sh dist/git https
test/all.sh     # about three minutes on 16 cores
test/suite.sh   # git's own tests, with bit alone and with git: how many pass without git's help. About seven minutes on 4 cores
```

Every test runs real git and bit on the same made-up repository and compares. `BIT` names another program to test, `GIT` another git.

| Script | Looks at |
|---|---|
| `fuzz_{read,diff,log,status,lists,short,merges,remote}.py` | random commands in random repositories; `merges` also in the middle of conflicts. `RANGES=1 fuzz_log.py` does ranges with paths, and drawings of what a search finds (`HOLES=1`: more of those that look at changes), `DATES=1 fuzz_log.py` what dates mean in words, `OBJECTS=1 RANGES=1` what `rev-list --objects` lists, and `ATTRS=1` puts attributes files with languages and drivers into every repository of `diff` and `log`, and `CODES=.5` asks more often for what tells by the exit code |
| `steps.py` BIN [NAME...] | the lists of `steps.txt`, step by step in two equal repositories: notes, attributes, trailers, hooks, `cherry`, `whatchanged`, replacements, `repack`, `prune` and `rerere` |
| `edge.py`, `shallow_write.py` | reading and writing where the history ends early: shallow clones of every depth, replaced and grafted parents |
| `add.py`, `commit.py`, `checkout.py`, `read_tree.py`, `commit_tree.py`, `hash_object.sh`, `write_tree.sh`, `update_ref.sh`, `index.sh` | one command each: files, index, refs, reflogs, output, status. `ENDS=1 FILTERS=1 add.py` runs commands with filters and `ident`. `MODES=1 add.py BIN SECONDS SEED` is `core.fileMode=false` with all commands that look at files, `ENDS=1` converted line ends |
| `front.py`, `hooks.py`, `fsync.py`, `renew.py`, `partial.py`, `links.py` | `-C` and `-c`, hooks, what is flushed, old objects used again, partial clones, refs that are links |
| `apply.py`, `marks.py`, `merge.py`, `merge_both.py`, `merge_file.py`, `stash.py` | random patches, branches and tags, merges, cherry-picks, reverts, rebases, stashes |
| `terminal.py` BIN SECONDS SEED | reading commands on a terminal: colours, widths, what is paged and how the pager ends; coloured graphs of random histories |
| `mail.py` BIN SECONDS SEED | `format-patch` with random options over random histories, and `am` with its mails onto branches that have moved on, with every way to go on or give up |
| `fsck.py` BIN SECONDS SEED | `fsck` on random repositories, whole and damaged in every way: loose objects, packs, refs, reflogs, objects without form |
| `blame_incremental.py` BIN SECONDS SEED | `blame` and `log -L` with random options over histories with moved, copied and indented lines, renames and merges |
| `reflog.py` BIN SECONDS SEED | `reflog expire` and `delete` on logs of half a year; `BISECT=1 reflog.py` does `bisect` instead, with every file it keeps in `.git` |
| `settings.py` BIN [read or write] [PART/PARTS] | every setting that `git help --config` lists, one at a time, against 43 commands that read or 27 that write: which make a command hand over, and which change its output in another way than git's. All parts together take a while: 6 for `read` and 60 for `write` are about a minute each or less |
| `live.sh BIN` | which calls bit answers itself, and which go to git |
| `partial_cut.py` BIN | commands in a partial clone whose remote is gone, has lost an object, or is cut off after any number of bytes: a message, a status, nothing changed, and it works again afterwards |
| `race_reads.py` BIN | every reader, and everything that writes commits or moves refs (`merge`, `pull`, `rebase`, `cherry-pick`, `revert`, `stash`, `commit`, `fetch` and more), while a clean-up moves all objects between files and packs, refs are packed and locked for a moment, and branches and worktrees come and go. strace holds each reader up at every file it opens, so the moment that matters always comes |
| `clone.py`, `fetch.py`, `pull.py` BIN | the network commands over HTTP, from git's own http-backend on this machine (`https_server.py`); `clone.py` also clones from folders, with objects lent by others; `HERE=1 pull.py BIN` does pulls, fetches and pushes that need no server |
| `config.py` BIN SECONDS SEED | changes of config files and questions about them |
| `remote.py` BIN SECONDS SEED | `clone`, `ls-remote`, `push`, `remote` and fetches from several remotes, with folders, through `ssh` (a stand-in runs the command here) and over HTTP with a login; both repositories, output and hooks. `lies` sends damaged packs to `receive-pack` |
| `clone_lies.py`, `fetch_lies.py` BIN SECONDS | servers that send damaged or incomplete packs, and fetches killed at random |
| `populate.py` | filling an empty working tree, as `clone` does; `all.sh` leaves it out |
| `init.py`, `worktree.py`, `names.py` | new repositories and worktrees, the length of short names; `init.py` also works on a machine without git; `worktree.py` also goes through the commands of every day beside a bare repository |
| `kill.py`, `race.py`, `packing.py` | `SIGKILL` at every system call; both gits at once in one working tree; reading refs while they are packed |
| `packed_damage.py` | every byte of `packed-refs` damaged in turn |
| `ship.sh BIN` | bit first on `PATH` as `git`: hooks, aliases, helpers, a missing original |
| `noproc.sh` | a system without `/proc`: what bit cannot do ends with 127 and never starts itself again |
| `trial.py` | hours of made-up sessions in a real project's clone |
| `gc/gcdiff.py`, `gc/pcdiff.py` SEED SECONDS | random repositories, whole and partial, after both `gc`s |
| `gc/torn.py`, `gc/damage.sh`, `gc/locks.py`, `gc/leftovers.py`, `gc/notes.py`, `gc/links.py` | damaged roots, damaged objects, what killed commands left behind, the time limit, refs that are links |
| `gc/writers.py` SECONDS | `gc` again and again beside eight gits that commit |
| `gc/kill.py`, `gc/failures.sh`, `gc/background.sh` | a `gc` killed at random, on a full disk, and in the background; they need `gc/mkcase.py` |
| `gc/mkcase.py`, `gc/mkpartial.py` | the clones for the timings: 7,400 packs, 143,000 loose objects, 216 worktrees |
| `everyday.py`, `climb.py`, `speed.sh`, `speed.py`, `ab.py`, `cost.py` | times and memory; `cost.py BIT grows` fails when a command takes far more than four times as long for four times as many files |
| `why.py OUT` | builds a bit that says where it hands a call over |

A test proves nothing about a call that was handed over. Most print how many were.
