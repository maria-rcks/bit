# Where this code comes from

bit was written by AI agents that had git's source open, and parts of it are ports. So it has git's license, GPL-2.0-only.

Three parts were written by different agents: reading (two, one after the other), writing (one), and packs and maintenance (one). This list was made from what each of them recorded of its own work. The records of the earliest hours are incomplete, so a file may be missing. That doesn't change the license, which follows from the files that are certain.

## Read for the code

**git 2.47.3** (GPL-2.0-only)

| File | What was opened | Used in |
|---|---|---|
| `diffcore-delta.c` | about the first 240 lines: how similarity is scored | `lib/renames.blood`, a port |
| `diffcore-rename.c` | lines 60 to 420 and most of its main functions: how renames are paired | the same |
| `builtin/checkout.c` | `skip_merge_working_tree`, `switch_branches`, `cmd_checkout` | `write/checkout.blood` |
| `builtin/reset.c` | `cmd_reset`, `reset_index`, `read_from_tree`, `update_index_from_diff`, `reset_refs`, `print_new_head_line` | `write/checkout.blood` |
| `builtin/worktree.c` | `add_worktree`, `checkout_worktree` | `write/worktree.blood` |
| `read-cache.c` | `ie_match_stat`, and searches for the racy flags and `refresh_index` | `lib/index_write.blood`, `lib/refresh.blood` |
| `convert.c` | `check_global_conv_flags_eol`, `will_convert_lf_to_crlf`, `crlf_to_git`, `output_eol` | `lib/outgoing.blood`, `write/add.blood` |
| `object-file.c` | `freshen_packed_object`, `freshen_file` | `lib/object_write.blood` |
| `cache-tree.c` | the start of `update_one` | `lib/tree_write.blood` |
| `builtin/commit.c`, `diff-lib.c`, `config.c` | single lines, found by searching | `write/commit.blood`, `write/add.blood`, `lib/front.blood` |
| `merge-ort.c` | `collect_merge_info_callback`, `collect_rename_info`, `handle_content_merge`, `process_renames`, `process_entry` and their messages | `lib/ort.blood`, a port |
| `diffcore-rename.c` | `diffcore_rename_extended`, `find_identical_files`, `find_exact_renames`, `find_basename_matches`, `idx_possible_rename`, the folder counts, `record_if_better`, `find_renames` | `lib/merge_renames.blood`, a port |
| `builtin/merge.c` | the order of its steps, its messages and files | `write/merge.blood`, rules and wording |
| `builtin/stash.c` | how a stash is made, applied and dropped, its messages | `write/stash.blood`, rules and wording |
| `merge-ort.c`, `diffcore-rename.c`, `hashmap.c`, `strmap.c` | later also the rest of the first, and the others in full: the order in which renames and folders are looked at | `lib/ort.blood`, `lib/merge_renames.blood` |
| `apply.c`, `builtin/init-db.c`, `setup.c`, `builtin/branch.c`, `branch.c`, `builtin/tag.c`, `builtin/commit.c`, `wt-status.c` | may have been opened for single rules or wording; which parts wasn't recorded | `write/apply.blood`, `write/edit.blood`, `write/init.blood`, `write/marks.blood` |
| `builtin/gc.c`, `builtin/repack.c`, `builtin/pack-objects.c`, `builtin/prune.c`, `builtin/reflog.c` or `reflog.c`, `reachable.c`, `revision.c`, `list-objects.c`, `packfile.c`, `promisor-remote.c` | copies were kept at hand while the clean-up was written; which functions were read wasn't recorded | `transport/`: `cmd_gc`, `repack`, `reflog`, `roots`, `graph`, `odb`, `refuse` |

**git's `xdiff`** (LGPL-2.1-or-later, by Davide Libenzi and the git project): `lib/xdiff.blood` is a port. Which of its files were opened wasn't recorded; take all of them as read. `lib/blank.blood` uses inner functions of the port.

Two more of its files, in full: `xmerge.c`, ported in `lib/merge_lines.blood`, and `xhistogram.c`, ported in `lib/histogram.blood`. The second was written by Google and the authors of JGit, under the Eclipse Distribution License.

**Blood 0.0.20** (MIT, by Anomaly): the guides, the standard library, and the packages `git`, `diff` and `regex`, which are built into the program.

**[T3 Code](https://github.com/pingdotgg/t3code)**: one file, `GitVcsDriver.ts`, for the order and settings of the commands with which it saves a working tree. Nothing was taken from it but that order, for the tests.

## Written from the documentation

Refspecs, revision names, `rev-parse`, `grep`'s options, porcelain v2, colours and whitespace checks were written from git's manual pages. Where those leave something open, git was run and its output taken as the answer.

For `clone`, `fetch`, `pull`, `backfill`, `blame` and the untracked cache their authors noted git's documentation of formats and protocols, and nothing about its source.

## Read for the tests

Parts of git's own tests were read when they failed:

- `t0600`, `t1450`, `t2020`, `t2400`, `t3306`, `t4015`, `t4058`, `t5312`, `t5316`, `t5319`, `t5326`, `t5560`, `t5561`, `t6430`, `t7102`, `t7201`, `t7700`
- `t3207`, `t3509`, `t4122`, `t6415`
- at least one more, which wasn't recorded

`t/helper` was only built and run. No test of git is in this repository; `test/setup.sh` fetches git.

## Not from a file

The authors are language models that know git's inner workings from training. Some rules were written from there and then checked by running both programs: how `--since` ends a walk, for one. Many messages are git's own wording, because they have to be the same.

## Only run, to compare

git 2.98.0, libgit2 2.0.0 and gitoxide 0.62.0. None of their source was opened.
