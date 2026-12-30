#!/bin/sh
# stands in for the original git and records that it was used
[ -n "$HANDOFF" ] && echo "$*" >>"$HANDOFF"
for g in "${GIT:-/opt/git-2.47.3/bin/git}" /usr/bin/git; do [ ! -x "$g" ] || exec "$g" "$@"; done; exit 127
