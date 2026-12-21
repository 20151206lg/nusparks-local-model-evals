#!/bin/bash
# run_fable_oc.sh [cells] : Qwen4-35B-A3B Fable-5 coding distill (Q4_K_M, text only) through OpenCode 2.x (effort high via config body). Caps as run_fable_pi.sh (150 min, 400 tool calls). Needs RUN.
source "$(dirname "$0")/env.sh"
for c in ${@:-PG}; do run_cell.sh $c fable-oc 150 400; done
tl.sh "ALL CELLS DONE"
