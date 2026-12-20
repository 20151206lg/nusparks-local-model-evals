#!/bin/bash
# noshell.sh -c COMMAND : Pi's shell for round 1 (TASK.md: no shell). Pi keeps its bash tool defined (Glimmer calls it even when it is not offered, and
# llama-server then answers HTTP 500), but only a plain `ls [args]` on one line runs; everything else is refused, like the Kilo noshell run config.
# Newlines and carriage returns are refused first: bash's [[:space:]] matches them and `=~` tests the whole string (a reviewer showed `ls\necho x` ran).
deny(){ echo "denied: there is no shell in this round (TASK.md); only a plain ls is allowed" >&2; exit 126; }
[ "${1:-}" = "-c" ] || deny
cmd=$2
case $cmd in *$'\n'*|*$'\r'*) deny;; esac
if [[ "$cmd" =~ ^[[:blank:]]*ls([[:blank:]]+[-A-Za-z0-9_./[:blank:]]*)?[[:blank:]]*$ ]]; then exec /bin/bash -c "$cmd"; fi
deny
