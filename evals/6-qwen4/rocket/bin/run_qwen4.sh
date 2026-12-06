#!/bin/bash
# run_qwen4.sh [cells] : Qwen4-35B-A3B Balanced (Strata, pictures on). Pi uses the thinking level in ~/.pi/agent/settings.json (medium). Wall cap 90 min, 400 tool calls. Needs RUN.
source "$(dirname "$0")/env.sh"
for c in ${@:-G PG}; do run_cell.sh $c qwen4 90 400; done
tl.sh "ALL CELLS DONE"
