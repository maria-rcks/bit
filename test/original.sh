#!/bin/sh
# stands in for the original git and records that it was used
[ -n "$HANDOFF" ] && echo "$*" >>"$HANDOFF"
exec /opt/git-2.47.3/bin/git "$@"
