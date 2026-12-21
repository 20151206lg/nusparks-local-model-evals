#!/bin/bash
# init_run.sh : creates a NEW run directory (refuses if it exists) and points runs/CURRENT.env at it (that pointer file is overwritten by design). `source` CURRENT.env afterwards.
set -eu; export RUN=$HOME/local-llm/rocket/runs/$(date +%Y%m%d-%H%M%S)
[ ! -e "$RUN" ] || { echo "refusing: $RUN already exists"; exit 1; }
mkdir -p "$RUN"; date +%s > "$RUN/.start"; : > "$RUN/live.log"; : > "$RUN/timeline.log"
echo "export RUN=$RUN" > $HOME/local-llm/rocket/runs/CURRENT.env; echo "$RUN"
