# How bit works

One program. It answers a command itself or hands the whole call to the git that was there before, and it decides that before it writes or prints anything.

| Folder | Holds |
|---|---|
| `lib/` | repositories, settings, names, objects, refs, the index, diffs, locks: one library for all commands |
| `read/` | commands that read |
| `write/` | commands that write |
| `transport/` | packs, clean-up, remotes, git's protocol |
| `https/`, `tls/` | `git-bit-https`, a program of its own that `git` starts to talk to a server. It isn't part of `git` because its library would make every start a third slower. Blood's own `tls.awslc` can't take its place: it speaks only TLS 1.3 and isn't made for musl |

## Handing over

- Handing over is `exec`: same process, arguments, folder and environment.
- The original is the first `git` in the usual folders, and then in those `PATH` names in full, that isn't bit. `BLOOD_GIT_ORIGINAL`, an absolute path, goes before them. A script counts unless it leads back to bit.
- `BLOOD_TOOLS_OFF=1` sends every call to the original.
- Without any other git on the machine, bit does what it can, also the forms it would leave to git for speed. The rest ends with exit 127 and says so.
- Hooks, aliases and `git-foo` helpers are the original's. Inside them, `git` is the original.
- A setting, an option or a file bit doesn't know is a reason to hand over. A setting counts only for the commands it concerns, and one that repeats git's default counts as not set. `test/settings.py` tries every setting git lists.

## On a terminal

`lib/pager.blood` starts the pager that git would, for the same commands: `GIT_PAGER`, `pager.NAME`, `core.pager`, `PAGER`, or else `less`, with `LESS=FRX` unless that is set. A copy of the process does the work and writes into the pager; the first one only waits for both, so the shell comes back when the pager has ended, however the command did. Where no pager was chosen and there is no `less`, everything is printed directly. An answer without a word starts no pager, where git opens an empty one.

## Rules for commands that write

1. Take git's own lock, read again under it, write, rename. Never write a live file in place. The lock of a ref, `packed-refs` or `shallow` is waited for, up to a second, because a clean-up holds those for a moment. That of the index isn't.
2. Objects first, then the index, then refs with their reflogs. A crash may leave objects nobody needs, and nothing else.
3. A lock goes away on every way out. A forked guardian removes it even after `SIGKILL`.
4. **A power cut can take the last commits and stashes with it.** That is so with git's defaults, and bit has the same ones. Where a machine may lose power, turn flushing on, for everybody with `git config --system core.fsync committed` or for yourself with `--global`; each commit then waits for the disk. `core.fsync` says what reaches the disk before it gets its name, with git's usual parts: packs, their indexes and the commit graph, but not loose objects, the index or refs. `committed` adds loose objects and refs. With refs, the folder is flushed after the rename too, the line in a reflog before its ref moves, and a reflog that `stash drop` or `stash pop` writes anew before it takes the old one's place; `init` flushes `config` and `HEAD`. git does none of that: after a power cut its `refs/stash` can be there while `stash list` lacks the newest entry. `core.fsyncMethod` is read, but we always wait for the disk, which is more than `writeout-only` and `batch` promise. Packs are flushed even with `none`.

## What it answers

### Reading

| Command | Answered | Handed over |
|---|---|---|
| `show` | commits, tags, folders and files, several at once; merges in the combined form (`--cc`, `-c`), with `-m` or `--first-parent` | |
| `diff` | commits, `A..B`, `A...B`, `--merge-base`, `--cached`, the working tree, two files of commits, `--no-index` with files, folders, pipes and `-`, also where there is no repository, `-R`, `--relative`, `--check`, `--ignore-blank-lines`, `-S`, `-G`, `--color-moved`, `--ws-error-highlight`; files in conflict, with `--ours`, `--theirs` and `--base` | `--patience`, `--histogram`, `--dirstat`. Binary patches have git's deltas and zlib's packing; where a file repeats itself a lot, the place a piece is copied from can be another one |
| `log`, `rev-list` | histories, ranges, `--not`, `--all` and the like, paths, formats, `--date`, `--reverse`, `--first-parent`, `-m`, `--full-history`, searches with `-S`, `-G`, `--pickaxe-regex`, `--pickaxe-all`, `--find-object` of a file, `--diff-filter`, `--grep`, `--author`, `--since`, `--decorate`, `--graph`, `--follow`, `--topo-order` and `--date-order`, `--ancestry-path`, `--left-right`, `--cherry-pick` and `--cherry-mark`, `--objects`, `--stdin` and `--glob` for `rev-list`, `-L` for lines, patterns and functions; `--check` and `--exit-code` | `--boundary`, `--full-history`, `--filter`, `--disk-usage`, `--graph` with `-z`, `--cc` with a search in changes |
| `grep` | every option but these | `--and`, `--or`, `--not`, `-p`, `-W`, `--all-match` |
| `status` | every format, `--ignored`, path patterns, `-v`; merges, picks, reverts, rebases, `am` and bisections in progress; submodules, with `--ignore-submodules` and the settings for it | |
| `rev-parse`, `merge-base` | names, ranges, upstreams, reflogs, places; `--all`, `--is-ancestor`, `--fork-point`, `:/TEXT`, `^{/TEXT}` | `--octopus` |
| `branch`, `tag`, `for-each-ref` | lists with `--format`, `--sort`, `--contains`, `--merged`, `--points-at`, `-v`, `-n` | `%(trailers)`, `%(raw)`, `%(describe)`, columns |
| `config` | every command and option, also the older ones: all scopes, `--type`, `--show-origin`, changes under git's own lock | `edit`, `--get-urlmatch`, sections like `[a.b]` |
| `ls-files` | every list and option, with `--format`, `--error-unmatch`, `-x`, `--eol` and `--directory` | `--with-tree`, `-X`, paths that are left out next to others |
| `ls-tree`, `cat-file` | every option but these; `--batch`, `--batch-check` and `--batch-command` answer line by line | `cat-file --textconv`, `--filters`, `--follow-symlinks` |
| `diff-tree`, `diff-index`, `diff-files` | two trees or a commit, `-r`, `-t`, `--root`, with the options for changes below | `--stdin`, merges, files in conflict |
| `describe`, `name-rev` | every option but these | `describe` of a file, `name-rev --stdin` |
| `show-ref`, `symbolic-ref`, `count-objects`, `var`, `check-ref-format` | every option | `var -l` |
| `blame`, `annotate` | a file, also on disk, only added, renamed or in the middle of a merge, ranges of commits, `--since`, `--first-parent`, `--reverse`, `--contents`, `-L` with numbers, patterns and functions, several times, `-w`, `-M`, `-C` up to three times, `-p`, `--line-porcelain`, `--incremental`, `-c`, `-s`, `-l`, `-e`, `-n`, `-f`, `-b`, `-t`, `--root`, `--abbrev`, `--date`, `--color-lines`, `--color-by-age`, `--ignore-rev`, `--ignore-revs-file`, and the `blame` settings | `-S`, `--score-debug`, `--show-stats`, and lines that a commit to be ignored has changed |
| `remote` | `remote`, `-v`, `get-url`, `show` | `show` of a remote with refspecs for pushing |
| `reflog` | `show`, `list`, `exists`, `expire` and `delete` with every option, the `gc.reflogExpire` settings, and `log -g` with every format | paths and searches, `gc.PATTERN.reflogExpire` |
| `check-attr` | every option | `builtin_objectmode` |
| `cherry`, `whatchanged` | all but a limit for `cherry` | `whatchanged --graph` |
| `check-ignore` | every option, with paths or `--stdin` | patterns in place of paths, submodules |
| `patch-id` | `--stable`, `--unstable`, `--verbatim` | |
| `show-branch` | every option; `--reflog=N,BASE` with a number as its base | `--reflog=N,DATE` |
| `format-patch` | ranges, `-N`, `--root`, paths, `--stdout`, `-o`, `-n`, `-N`, `-k`, `-v`, `-s`, `--cover-letter`, `--rfc`, `--subject-prefix`, `--from`, `--to`, `--cc`, `--in-reply-to`, `--thread`, `--signature`, `--suffix`, `--numbered-files`, `--zero-commit`, the options of `diff`, and the `format` settings for these | `--attach`, `--inline`, `--output`, `--base`, `--thread=deep`, notes |
| `fsck` | every option: `--full`, `--strict`, `--connectivity-only`, `--unreachable`, `--no-dangling`, `--no-reflogs`, `--cache`, `--root`, `--tags`, `--lost-found`, `--name-objects`, `--verbose`, `--progress`, objects to start from, and the `fsck` settings with `skipList`; loose objects, packs with their indexes, the commit graph and the multi-pack index. Exit status and words are git's | repositories with alternates, pack indexes of version 1 |
| `range-diff` | every way to name the two sides, with paths, `-s`, `-U`, `--creation-factor`, `--left-only`, `--right-only` | colours, `--stat`, notes, more than 1,500 commits |
| `shortlog` | `-s`, `-n`, `-e`, `-c`, `-w`, `--group` by a person or a format, `--format`, everything that picks commits, and a log to read | `--group=trailer:` |
| `check-attr` | | all |

Options for changes: `-p`, `-U`, `-W`, `--inter-hunk-context`, `--text`, `--stat` with all its numbers, `--compact-summary`, `--shortstat`, `--numstat`, `--summary`, `--raw`, `--name-only`, `--name-status`, `-s`, `-z`, `--full-index`, `--abbrev`, prefixes, `-M` with or without a threshold, `--no-renames`, `--diff-filter`, `-w`, `-b`, `--ignore-space-at-eol`, `--minimal`, `--color`.

A file whose times changed but not its content is noted in the index on the side, under git's own lock, as git does. Nobody waits for that lock.

The commands that need no files work in a bare repository and inside of a `.git` too.

`--git-dir`, `--work-tree`, `GIT_DIR`, `GIT_WORK_TREE` and `GIT_INDEX_FILE` are followed, so hooks can ask. Clones, `worktree`, `gc` and everything that talks to a server hand over when one of them is set.

### Writing

| Command | Answered |
|---|---|
| `notes` | every subcommand but `merge`; `log` and `show` print notes, with `--notes`, `core.notesRef` and `notes.displayRef` |
| `replace` | `-l` with its formats, `-d`, `-f` and `--graft`; every command reads what stands in for an object |
| `interpret-trailers` | every option, and the settings but `trailer.NAME.command` |
| `hook run` | with `--ignore-missing` and `--to-stdin` |
| `rerere` | every subcommand; merges, picks, rebases, reverts and stashes remember how conflicts were settled when `rerere.enabled` says so |
| `repack`, `prune` | `-a`, `-A`, `-d`, `-l`, `-k`, `--cruft`, `--unpack-unreachable`, `--expire`, `-n`, `-v`: the work of `gc`, with its care for what others are writing. No `--keep-pack` or `--max-pack-size`; `--geometric` makes one pack |
| `add` | every form but `-p`, `-e` and `--refresh`, from any folder |
| `commit` | what is staged, `-a`, or some paths (`-i`, `-o`); a message from `-m`, `-F`, `-C`, `-c`, `--fixup`, `--squash` or an editor, with `-s`, `--trailer`, `--cleanup` and `-v`; `--amend`, `--author`, `--date`, `--reset-author`, `--dry-run`; `-p`, `-S`; hooks; commits that end a merge, a pick or a revert. No templates |
| `checkout`, `switch` | a branch, tag, commit, `-`, `@{-N}` or `:/TEXT`; `-b`, `-B`, `-c`, `-C`, `--track`, `--detach`, `--orphan`, `-f`, a remote's branch by its short name, staged changes that come along, `--recurse-submodules`, `-m`, and the `post-checkout` hook |
| `checkout -- PATHS`, `restore` | from the index or a tree, `--staged`, `--worktree`, `--ours`, `--theirs`, `-m`, `-p`, with names or patterns |
| `reset` | `--hard`, `--soft`, `--mixed`, `--merge`, `--keep`, `-q`, and paths from `HEAD` or another tree |
| `rm`, `mv` | all their options but `--pathspec-from-file` and `mv --sparse` |
| `sparse-checkout` | `init`, `set`, `add`, `list`, `reapply`, `disable` and `check-rules`, with folders or `--no-cone` patterns. Folders with wildcards in their names, `--sparse-index` and `--rules-file` go to git. The other commands know which files are left out; `update-index`, `apply` to the index and `stash` with paths that lead there go to git |
| `merge-tree` | the merge as a tree, with `--merge-base`, `-X ours`, `-X theirs`, `--name-only`, `--[no-]messages`, `-z`, `--stdin` and `--allow-unrelated-histories`, also in a bare repository. The old form with three trees goes to git |
| `update-index` | `--cacheinfo`, `--index-info`, `--stdin`, files by name with `--add`, `--remove`, `--replace` and `--force-remove`, `--chmod`, `--refresh`, `--[no-]assume-unchanged`, `--[no-]skip-worktree`. An index in which nothing changes is left alone; git writes it again |
| `archive` | tar files byte for byte like git's, of a commit or tree, of the folder one is in and of paths, with `--prefix`, `-o`, `-v`, `export-ignore` and `tar.umask`. `.tar.gz` too, compressed in bit's own way. `zip`, `export-subst`, `--remote`, `--add-file` and `--mtime` go to git |
| `bundle` | `create` from names, ranges, `--not`, `--all`, `--branches`, `--tags` and `--remotes`, `verify`, `list-heads`, `unbundle`. `fetch`, `pull`, `clone` and `ls-remote` read them too. Limits like `--since` and shallow or partial repositories go to git |
| `clean` | `-f`, `-d`, `-x`, `-X`, `-n`, `-q`, `-e` with plain patterns, and paths. No `-i` |
| `remote` | `add`, `rename`, `remove`, `set-url`, `set-head`, `set-branches`, `prune`, `update` |
| `init` | an ordinary or a bare repository |
| `branch` | making, moving, copying and deleting them, any number at once, and `-u`, `--unset-upstream`, `--track` |
| `tag` | making, moving and deleting tags, with `-a`, `-m`, `-F`, `-e`, `--trailer`, `--cleanup` or an editor, `--create-reflog`, `-s` and `-u` to sign |
| `apply` | patches of `git diff` and `diff -u`, binary ones too, several at once and from any folder: to the files, `--index`, `--cached`, `-3`, `-R`, `--reject`, `-N`, `--check`, `--stat`, `--numstat`, `--summary`, `-p`, `--directory`, `--include`, `--exclude`, `--whitespace`, `--ignore-whitespace`, `--recount`, `--unidiff-zero`. Copies, files that attributes convert and `-C` go to git. When one of several patches doesn't fit and the index takes part, nothing changes; git leaves the files of the earlier ones changed. `-N` only enters new files, where git also drops all others from the index |
| `merge` | one side, with `--ff-only`, `--no-ff`, `--no-commit`, `--squash`, `-m`, `-F`, `-e`, `--log`, `--signoff`, `--cleanup`, `--autostash`, `-X ours` or `theirs`, `-s ours`, unrelated histories, hooks, the settings for all of these; conflicts, `--continue`, `--abort` and `--quit`. Several branches at once where nothing is in conflict. No `-s resolve` or `subtree`, and no `-X` but `ours`, `theirs`, `diff-algorithm`, `find-renames` and `no-renames` |
| `cherry-pick`, `revert` | commits and ranges, `-n`, `-x`, `-s`, `-e`, `-m`, `-X`, `--ff`, `--allow-empty`, `--empty`, and `--continue`, `--skip`, `--abort`, `--quit`. No `--cleanup` |
| `rebase` | onto a branch or commit, `--onto`, `--keep-base`, `-i` with every step but `label`, `reset`, `merge` and `fixup -C`, `-x`, `--autosquash`, `--autostash`, `--fork-point`, `-X`, `--empty`, `-f`, and going on, back or on without. `--root`, `--signoff`, `--update-refs`. No `-r`, `--stat`, `--apply`, `--ignore-whitespace`, `--reset-author-date` or `--committer-date-is-author-date` |
| `am` | mails from files, mailboxes and the standard input, `-3`, `-s`, `-k`, `--keep-non-patch`, `-m`, `-c`, `--reject`, `--whitespace`, `--ignore-whitespace`, `--directory`, `--empty`, `--committer-date-is-author-date`, `--ignore-date`, hooks, and `--continue`, `--skip`, `--abort`, `--quit`, `--retry`, `--allow-empty`, `--show-current-patch`. The files in `.git/rebase-apply` are git's own, so either can go on where the other stopped. `-i`, `-S`, `rerere`, Maildir folders, mails in several parts and other formats than mbox go to git |
| `bisect` | `start` with commits, paths, `--no-checkout`, `--first-parent` and terms of your own, `good`, `bad`, `new`, `old`, `skip`, `next`, `reset`, `terms`, `log`, `replay`, `run`, `view`. The notes in `.git` are git's own, so either can go on where the other stopped. `next` with only a bad commit, at a terminal, goes to git, and so does `view` where `gitk` could open |
| `column` | every option but `--raw-mode`. `branch`, `tag` and `status` take `--column` and the `column` settings too |
| `stash` | `push` with paths, `-u`, `-a`, `-k`, `-S`, `-m` and `-q`, `save`, `create`, `store`, `pop`, `apply`, `branch`, `drop`, `list`, `show`, `clear`. `-S` for a file that changed again since, and `--index` on another commit go to git |
| `verify-commit`, `verify-tag`, `tag -v` | signatures of OpenPGP, X.509 and SSH, by the programs that `gpg.format` and its like name. The same signs: `commit -S`, `tag -s`, `-u`, `--gpg-sign` for merges, picks and rebases, and the settings for all of them. `log --show-signature`, `%G?` and its kin, and `merge --verify-signatures` go the same way |
| `difftool`, `request-pull` | every option but `difftool --no-index`, with the known tools and those of the settings. `mergetool` goes to git |
| `credential`, `credential-store`, `credential-cache` | all of them, by gitcredentials(7), for bit's own logins too. Without a helper that knows one, `GIT_ASKPASS` or the terminal is asked. Files and sockets are for the user alone, and no message quotes a secret, which is why some say less than git's |
| `submodule` | `add`, `status`, `init`, `update`, `sync`, `foreach`, `summary`, `deinit`, `set-url`, `set-branch`, `absorbgitdirs`, with `--recursive`. What happens inside of one is done by bit, started in its folder. A command in `submodule.NAME.update` only counts in the user's own settings |
| `worktree` | `add` with `-b`, `-B`, `--detach`, `-f`, `--no-checkout`, `--lock`, `--orphan` and tracking; `list`, `remove`, `prune`, `lock`, `unlock`, `move`. No `repair`. All commands work in a worktree of a bare repository |
| `checkout-index` | every option |
| `write-tree`, `read-tree`, `commit-tree`, `hash-object` | common forms, `read-tree` with one to three trees, `-m`, `--reset`, `-u`, `-i`, `-n`, `--aggressive`, `--prefix`, `--index-output` and `--empty` |
| `mktree`, `stripspace`, `verify-pack` | every option; `stripspace` knows `core.commentChar` and `core.commentString`. What is broken in a compressed object is not named as closely as zlib does it |
| `fast-export` | every option but `--anonymize` and `--stdin`. `-C` finds renames only, and copies are written as files. With `-M`, a commit in which a file and a folder change places is written without renames: git's stream can't be imported there |
| `fast-import` | every command and option. Objects are stored one by one below `fastimport.unpackLimit`, and in one pack with deltas from there on, without a limit on its size. Paths with `..` or `.git` in them are refused, which git 2.47 takes. Notes go where the notes that are there have theirs; the folders are not laid out anew |
| `update-ref` | one ref, or with `--stdin`, `-z` too, any number at once: all are locked and checked before the first one changes. `prepare` keeps the locks until `commit` or `abort`. `symref-*` commands go to git |

An attributes file that is missing in the working tree counts as the index has it, and one that a command is about to write counts as it will be. Line ends are converted both ways, as `text`, `eol`, `core.autocrlf`, `core.eol` and `core.safecrlf` say. Filters convert files as gitattributes(5) describes them: `clean` and `smudge`, or a `process` that stays, with `required` and with files that come later. What they make is collected in full before the first file changes, so a filter that fails or dies never leaves half a file, and a required one that fails leaves everything as it was. git stops in the middle then, with files missing. `git lfs` works with bit as the only git. `ident` counts too. Submodules, other encodings, SHA-256 and reftable go to the original.

A command that isn't git's own is an `alias.NAME`, or a program `git-NAME` in the `PATH`.

`diff`, `-diff` and `binary` in attributes files count, and so do git's 25 built-in languages: in the heading of a hunk, for `-W`, `-L :NAME` and `--word-diff`. So do `xfuncname`, `funcname`, `wordRegex` and `binary` of a `[diff "NAME"]` of your own. `textconv`, `command` and `algorithm` go to the original. `core.whitespace` and the `whitespace` attribute count in diffs; `apply` and `am` leave them to the original.

A rebase, a cherry-pick or a revert that stops keeps the same notes in `.git` as git does, so either of the two can go on with what the other began. Work that `--autostash` puts away has its name on the disk before the first file changes. The help below a list to edit is in our own words.

`merge`, `conflict-marker-size` and `binary` in attributes files count in every merge. Drivers of one's own are for the original.

### Servers

`clone`, `fetch`, `pull`, `push`, `ls-remote` and `backfill`, with three kinds of address:

- **HTTP and HTTPS**, through `git-bit-https`. A login comes from the address, from the credential helpers of the settings or from `GIT_ASKPASS`, and goes to that program over a pipe, never as an argument.
- **`ssh`** in both forms, through the `ssh` of this machine, or what `GIT_SSH_COMMAND`, `core.sshCommand` and `GIT_SSH` name.
- **Folders** on this machine and `file://`. `clone` links the objects of a folder instead of copying them. For the rest bit starts itself as the other side. `--shared`, `--reference`, `--reference-if-able` and `--dissociate` leave them where they are, or take what is missing only.

A pack is checked in full before a ref moves, and a server that sends too little or something else is refused. After a push our copy of a ref moves only once the other side has said that its own did.

bit is also the other side, for a git elsewhere that comes through `ssh`: `upload-pack` and `receive-pack`, also when it is started by the names `git-upload-pack` and `git-receive-pack`. `receive-pack` runs the hooks `pre-receive`, `update`, `post-receive`, `post-update` and `push-to-checkout`, with push options, and knows `receive.denyCurrentBranch=updateInstead`. While `pre-receive` decides, the objects of the push are in a folder of their own, where commands in the hook find them; if it refuses they are gone. A repository with a `proc-receive` or `reference-transaction` hook is for the original.

Submodules go along with `clone`, `fetch`, `pull` and `push` as `--recurse-submodules` and the settings say. Proxies, client certificates, `git://` and signed pushes are for the original.

### Partial clones

In a clone with `--filter=blob:none` files come from the remote when a command needs them, as in git. A companion process, started before anything else and only in such clones, fetches what the store finds missing, all files of a step at once. When several remotes promised objects, the next is asked if one fails.

If a file can't be had, because the remote is gone, no longer has it or breaks off, the command ends there with the reason and exit 128. Nothing has changed by then: `restore` and `checkout -- PATHS` in git have already emptied files at that point. `GIT_NO_LAZY_FETCH=1` turns fetching off.

### Clean-up

`gc` and `maintenance run`, also `--auto`, in partial clones and with many worktrees. The commit graph, the lists for plain web servers and what `rerere` remembers are brought up to date without another git. Objects that another folder lends (`clone --shared`, `--reference`) are read, and never written or deleted. When a lender is gone and reflogs name what it had, `gc` stops, where git goes on. A commit graph with filters of changed paths, or in several files, stays as it is. After the year 2106 its dates follow the documented format, where git cuts them off.

- **Every root is read in full before anything goes:** refs, `HEAD`, index, reflogs and the notes of an unfinished merge or rebase, in every worktree. When one is empty, damaged or can't be read, bit stops with exit 128 and has changed nothing. git goes on in many of these cases, and then deletes work that hung on that file.
- **A locked ref** stops git's `gc` before it packs. bit packs, drops nothing, names each lock and its age, and exits 128.
- **`log --merges --no-merges`** together find merges here, and nothing in git. **`log A...B C..D`** can, rarely, show commits that git leaves out. Both are fixed in the reading code that is being tested now.
- **A local commit reached only through a fetched one**, in a partial clone, stays. git 2.47.3 drops it after two weeks, even a branch tip.
- **A reflog entry dated second 0** of 1970 is broken to git, and its `gc` drops it. bit's `gc` keeps it and what it names.
- **`worktree prune`** in git takes a worktree whose `gitdir` it fails to read for abandoned. bit doesn't.
- **It never fetches.** In a partial clone, what is missing stays missing. git's `gc` fetches such files one after the other when a clone has lost its `.promisor` marks.
- **It gives up after 15 minutes**, or after `BLOOD_GIT_GC_LIMIT` seconds, says what it was doing, and has changed nothing by then.
- **`repack -a -d` keeps unused objects of the last hour.** git throws all of them away. Whoever writes a commit or a stash stores its objects first and the ref last, and a `gc` in between may have put them in a pack already: git's `repack -a -d` then deletes what the ref is about to name. With git's `gc` and `repack -a -d` running beside `git stash`, 16 changes were lost in 1,085 stashes; here none in 8,506. git's `merge` beside them lost its new objects too, and bit's own `commit`, `merge` and `fetch` did before they were kept. Objects from the future stay as well, and the hour counts from when an object was written, so a `repack` every few minutes keeps no more than the last hour's. `gc --prune=now` takes everything at once, as in git.

### Known differences

- **A patch between stored versions shows what is stored.** git prints the file on the disk instead when it looks unchanged. Where an attributes file is missing or has changed since, its patch then has other line ends than the objects, and git's own `stash push -- PATH` can't take the changes out. bit prints the objects, and the stash works.
- **Sparse checkouts** cost git some work that bit keeps:
  - A switch or merge that brings a file where an untracked one is: git writes over it, and warns that it didn't. bit refuses, as both do elsewhere.
  - `stash pop` of a change to a file that is left out: git can drop the stash without bringing the change back. bit writes the file.
  - `sparse-checkout` with folders: git deletes a folder that has only ignored files left. bit leaves them.
  - `sparse-checkout set` with a path git turns down: git has switched the checkout to sparse by then, with no patterns. bit changes nothing.
- **`rm` of a file seen through a link:** where a tracked folder has become a link, git deletes the files in the folder the link leads to. bit only takes them out of the index.
- **`mv` that fails halfway:** git leaves what it moved so far in the new place, with an index that doesn't know. bit moves it back.
- **A file where a folder was, or the other way round:** where `stash push -- PATH` or `apply` can't write because an untracked file is in the way, git stops in the middle; bit says the same and has changed none of the files. Plain `stash` deletes such a file in git, and it is in no stash; the same goes for an ignored one with `-u`. bit puts exactly those files into the stash, where `-u` has its own, and says so; other untracked files stay where they are. Both bit and git bring them back with `stash pop`, `apply` and `branch`, and keep the entry where a place is taken again. With files of a folder that is in the place of a file, bit notes that file as deleted; git keeps it in its stash beside them, and then can't bring back either. A staged file in a folder that is a file in the other commit is lost in git's `switch`, `checkout` and `reset --keep`; bit refuses there too.
- **A reader that stops early, as in `git merge side | head -1`:** git can end in the middle, with `MERGE_HEAD` or a list of picks left behind. In bit the commands that change files or branches finish first, and their exit status is that of the work, not 141.
- **`rebase --skip` with a list that has a mistake in it:** git throws away what is staged and then says so. bit says so first and changes nothing.
- **`--word-diff` of a line with a NUL byte:** git cuts the line off there, with its mark. bit shows all of it.
- **`rev-list --objects` with hidden commits and paths:** in 1 or 2 of 100 random ranges bit lists some objects that the other side has already. git leaves those out.
- **`cherry-pick` and `revert` without a name to commit with:** git changes the files and then refuses. bit refuses first.
- **`clone --reference X --dissociate`:** git 2.47 fails to check out files when `X` has everything. bit's clone works.
- **`bisect skip A..B`:** for the one step that follows, git takes everything that leads to `A` for good, and can then name a wrong commit. bit only skips.
- **A merge git gives up on:** it takes your changes away and puts them back, which costs you folders with nothing in them. bit looks before it touches anything. It also gets out of some conflicts with `merge --abort` where git says that an entry isn't up to date.
- **Objects that can't be read:** git stops at one it comes across. Where bit doesn't need that object, `reset`, `checkout` and `switch` go on, or give another reason for refusing.
- **Warnings git prints and bit doesn't.** Files and exit status are the same:
  - when `.git/hooks`, `.git/info/exclude` or `.git/objects/pack` is there but closed to you;
  - about line ends, when `merge` or `stash` has just written a file that was committed with CRLF under a `text` rule. git also repeats such warnings, and those about lines in `.gitattributes`, a number of times that changes from run to run.
