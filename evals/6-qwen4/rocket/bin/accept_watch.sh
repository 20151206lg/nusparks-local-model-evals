#!/bin/bash
# accept_watch.sh : run the (GPU-free) acceptance of each cell as soon as its END line appears. Needs RUN.
source "$(dirname "$0")/env.sh"
for CELL in ${CELLS:-G-qwen4 PG-qwen4}; do
  until grep -q "$CELL END\|$CELL ABORT" "$RUN/timeline.log"; do sleep 20; done
  grep -q "$CELL ABORT" "$RUN/timeline.log" && continue
  sleep 5; run_accept.sh $CELL >> "$RUN/accept_watch.out" 2>&1; tl.sh "$CELL acceptance (no-GPU part) done"
done
tl.sh "ACCEPT WATCH DONE"
