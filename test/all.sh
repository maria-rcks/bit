#!/bin/bash
# all.sh [SECONDS]: every check that needs no big clone, side by side. SECONDS is for each random one, 45 unless given.
cd "$(dirname "$0")";  s=${1:-45}; export BIT=${BIT:-$(realpath ../dist/git)} BLOOD_GIT_ORIGINAL=${GIT:-/opt/git-2.47.3/bin/git}; o=$(mktemp -d); J=$(( $(nproc) / 8 + 1 ))
r() { n=$1; shift; ( "$@" > "$o/$n" 2>&1; echo "exit $?" >> "$o/$n" ) & }
for t in add commit checkout; do r $t python3 -I $t.py; done; wait
for t in commit_tree read_tree renew hooks front partial links fsync init names worktree marks apply merge merge_both stash; do r $t python3 -I $t.py; done; r race python3 -I race.py 12; r packing python3 -I packing.py 12; r hash_object bash hash_object.sh; r index bash index.sh
for p in same race; do r write_tree-$p bash write_tree.sh $p; r update_ref-$p bash update_ref.sh $p; done; wait
for t in read diff log status lists short merges; do r fuzz_$t python3 fuzz_$t.py "$BIT" "$s" $J; done; r fuzz_remote python3 -I fuzz_remote.py 1 "$s"; r remote python3 -I remote.py "$BIT" "$s"; r config python3 -I config.py "$BIT" "$s" 1; r packed_damage python3 packed_damage.py "$BIT"; r blame_incremental python3 -I blame_incremental.py "$BIT"; r edge python3 -I edge.py "$BIT"; r shallow_write python3 -I shallow_write.py "$BIT" "$s"; wait
r cost python3 -I cost.py "$BIT" grows; r noproc env -u BLOOD_GIT_ORIGINAL bash noproc.sh "$BIT"; r ship env -u BLOOD_GIT_ORIGINAL bash ship.sh "$BIT"; wait
for i in 1 2 3; do r gcdiff-$i python3 -I gc/gcdiff.py $i "$s"; r pcdiff-$i python3 -I gc/pcdiff.py $i "$s"; done; r torn python3 -I gc/torn.py; r locks python3 -I gc/locks.py; r leftovers python3 -I gc/leftovers.py; r notes python3 -I gc/notes.py; r writers python3 -I gc/writers.py 25; r gc-links python3 -I gc/links.py; r damage bash gc/damage.sh; wait
for c in write-tree read-tree update-ref add; do r kill-$c python3 -I kill.py $c; done; wait
for f in "$o"/*; do echo "$(basename "$f"): $(grep -a '^writers\|^packing\|DIFF\|WRONG\|LOST\|GONE\|^same:\|^kill:\|^race:\|differ$\|ALL GOOD\|mismatches\|bad' "$f" | grep -v 'WRONG 0' | head -4 | cut -c1-200 | tr '\n' ';') $(tail -2 "$f" | cut -c1-200 | tr '\n' ' ')"; done
