#!/bin/bash
# run_fable_pi.sh [cells] : Qwen4-35B-A3B Fable-5 coding distill (Q4_K_M, text only) through Pi, thinking medium (mapped to effort high). Caps: 150 min and 400 tool calls per cell. Needs RUN.
source "$(dirname "$0")/env.sh"
for c in ${@:-PG}; do run_cell.sh $c fable-pi 150 400; done
tl.sh "ALL CELLS DONE"
