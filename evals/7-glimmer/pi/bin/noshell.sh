#!/bin/bash
# noshell.sh -c COMMAND : Pi's shell for round 1 (TASK.md: no shell). Pi keeps its bash tool defined (Glimmer calls it even when it is not offered, and
# llama-server then answers HTTP 500), but only a plain `ls [args]` runs; everything else is refused, like the Kilo noshell run config.
[ "${1:-}" = "-c" ] || { echo "denied: no shell in this round" >&2; exit 126; }
cmd=$2
if [[ "$cmd" =~ ^[[:space:]]*ls([[:space:]]+[-A-Za-z0-9_./[:space:]]*)?[[:space:]]*$ ]]; then exec /bin/bash -c "$cmd"; fi
echo "denied: there is no shell in this round (TASK.md); only a plain ls is allowed" >&2; exit 126
