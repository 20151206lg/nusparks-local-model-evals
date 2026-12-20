#!/bin/bash
# run_glimmer.sh [cells] : Muse Glimmer 1.5 30B NVFP4 + Kilo (llama.cpp b13526, server reasoning effort high, 131072 context, text only). Wall cap 150 min, 400 tool calls. Needs RUN.
source "$(dirname "$0")/env.sh"
for c in ${@:-G PG}; do run_cell.sh $c glimmer 150 400; done
tl.sh "ALL CELLS DONE"
