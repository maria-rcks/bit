# How bit works

One program. It answers a command itself or hands the whole call to the git that was there before, and it decides that before it writes or prints anything.

| Folder | Holds |
|---|---|
| `lib/` | repositories, settings, objects, refs, the index, diffs, locks |
| `read/` | commands that read |
| `write/` | commands that write |
| `wlib/` | the shared library as the writing commands were tested with it. `lib/` has the same files as the reading commands were tested with. They become one again with the next round of tests |
| `transport/` | packs, clean-up, remotes |

## Handing over

- Handing over is `exec`: same process, arguments, folder and environment.
- The original is the first of `/usr/bin/git`, `/opt/homebrew/bin/git`, `/usr/local/bin/git` and `/bin/git` that exists, isn't bit and isn't a script. `BLOOD_GIT_ORIGINAL`, an absolute path, goes before them. `PATH` is never asked.
- `BLOOD_TOOLS_OFF=1` sends every call to the original.
- Without any other git on the machine, bit does what it can, also the forms it would leave to git for speed. The rest ends with exit 127 and says so.
- Hooks, aliases and `git-foo` helpers are the original's. Inside them, `git` is the original.
- A setting, an option or a file bit doesn't know is a reason to hand over.
- Forms that are right but slower than git somewhere go to the original too. `BLOOD_GIT_SLOW=1` turns them on, which the tests do.

## Rules for commands that write

1. Take git's own lock, read again under it, write, rename. Never write a live file in place.
2. Objects first, then the index, then refs with their reflogs. A crash may leave objects nobody needs, and nothing else.
3. A lock goes away on every way out. A forked guardian removes it even after `SIGKILL`.

## What it answers

### Reading

| Command | Answered | Handed over |
|---|---|---|
| `show` | `REV:PATH`; one commit with a format or any of the options below | merges with a diff, tags, trees |
| `diff` | commits, `A..B`, `A...B`, `--cached`, a commit against the working tree; from 10,000 files up the index against it | `--no-index`, conflicts |
| `log`, `rev-list` | limits, ranges, formats, `--date`, `--reverse`, `--first-parent`, `--left-right --count`, `--parents`, `--no-walk` | whole histories, `--graph`, `-G`, `-L` |
| `grep` | `-n -i -l -c -w -E -F -G -e -A -B -C`, working tree and commits, paths | `-P`, `-v`, `-o`, `-h`, several patterns |
| `status` | short and porcelain v1 (including `-z`) with literal paths or `-uno`. From 10,000 files up, whole-tree status including long format with untracked files | path patterns, exclusions, long format with paths or `-uno`, porcelain v2, whole-tree status with untracked files on smaller trees |
| `rev-parse`, `merge-base` | names, `--short`, `--verify`, `--abbrev-ref HEAD`, places such as `--show-toplevel`; two commits, `--is-ancestor` | `--symbolic-full-name`, `@{upstream}` |
| `ls-files`, `ls-tree`, `cat-file`, `for-each-ref`, `config --get`, `symbolic-ref HEAD`, `branch --show-current` | common forms | `ls-files -m`, `cat-file --batch`, listing branches |
| `remote` | `remote`, `-v`, `get-url` | changes |
| `blame`, `describe`, `reflog`, `shortlog`, `show-ref`, `diff-tree` | | all |

Options for changes: `-p`, `-U`, `--stat`, `--shortstat`, `--numstat`, `--summary`, `--raw`, `--name-only`, `--name-status`, `-s`, `-z`, `--full-index`, `--abbrev`, `--no-prefix`, `-M`, `--no-renames`, `--diff-filter`, `-w`, `-b`, `--ignore-space-at-eol`.

### Writing

| Command | Answered |
|---|---|
| `add` | `-A`, `-u`, `.` and plain paths, from the top folder |
| `commit` | what is staged, `-a`, or some paths; `-m`, `-F`, `--amend --no-edit`, `--allow-empty`. No editor, signing or hooks |
| `checkout`, `switch` | a branch, tag or commit; `-b`, `-B`, `-c`, `-C`, `--detach`, `-f`. When local changes are in the way, git decides |
| `checkout -- PATHS`, `restore` | from the index or a tree, `--staged`, `--worktree`; no patterns |
| `reset` | `--hard`, `--soft`, and `-q` for the index alone |
| `init` | an ordinary or a bare repository |
| `branch`, `tag` | making or deleting one name: `NAME [START]`, `-f`, `-d`, and for tags `-a -m` |
| `apply` | patches as `git diff` writes them, from a file or a pipe: to the files, `--index`, `--cached`, `--check`, `-R`. No binary parts |
| `merge` | a branch or commit, `--ff-only`, `--no-ff`, `--no-commit`, `-m`, `-X ours` or `theirs`; conflicts too |
| `stash` | `push` with `-u`, `-m` and `-q`, `pop`, `apply`, `drop`. Paths, `-k`, `-a`, `-p`, `--staged`, `clear`, `list`, `show`, and `--index` where something was staged go to git |
| `worktree add` | a new worktree with its files |
| `write-tree`, `read-tree`, `commit-tree`, `hash-object`, `update-ref` | common forms |

The normal build has no `reset`, and leaves `restore` and `checkout --` of folders, of `.` and of more than ten names to git. Submodules, filters, line ends that need converting, rebases, SHA-256 and reftable go to the original.

### Clean-up

`gc` and `maintenance run`, also `--auto`, in partial clones and with many worktrees. `commit-graph write`, `update-server-info` and `rerere gc` still start the original.

- **Every root is read in full before anything goes:** refs, `HEAD`, index, reflogs and the notes of an unfinished merge or rebase, in every worktree. When one is empty, damaged or can't be read, bit stops with exit 128 and has changed nothing. git goes on in many of these cases, and then deletes work that hung on that file.
- **A locked ref** stops git's `gc` before it packs. bit packs, drops nothing, names each lock and its age, and exits 128.
- **`log --merges --no-merges`** together find merges here, and nothing in git. **`log A...B C..D`** can, rarely, show commits that git leaves out. Both are fixed in the reading code that is being tested now.
- **A local commit reached only through a fetched one**, in a partial clone, stays. git 2.47.3 drops it after two weeks, even a branch tip.
- **A reflog entry dated second 0** of 1970 is broken to git, and its `gc` drops it. bit's `gc` keeps it and what it names.
- **`worktree prune`** in git takes a worktree whose `gitdir` it fails to read for abandoned. bit doesn't.
- **It never fetches.** In a partial clone, what is missing stays missing. git's `gc` fetches such files one after the other when a clone has lost its `.promisor` marks.
- **It gives up after 15 minutes**, or after `BLOOD_GIT_GC_LIMIT` seconds, says what it was doing, and has changed nothing by then.
- `prune`, `repack -d` and `reflog expire` run the original, after the same look at every root.

### Known differences

- **Objects that can't be read:** git stops at one it comes across. Where bit doesn't need that object, `reset`, `checkout` and `switch` go on, or give another reason for refusing.
- **Warnings git prints and bit doesn't.** Files and exit status are the same:
  - when `.git/hooks`, `.git/info/exclude` or `.git/objects/pack` is there but closed to you;
  - about line ends, when `merge` or `stash` has just written a file that was committed with CRLF under a `text` rule. git also repeats such warnings, and those about lines in `.gitattributes`, a number of times that changes from run to run.

### Not there yet

`fetch`, `push`, `clone`, `merge`, `rebase`, `stash`, `branch`, `tag` and the rest run the original.
