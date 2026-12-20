#!/bin/bash
# run_glimmer_pi.sh [cells] : Muse Glimmer 1.5 30B NVFP4 through Pi, pictures ON (BF16 mmproj), thinking high (the server effort the Kilo run used).
# Same caps as run_glimmer.sh (150 min, 400 tool calls), so client and pictures are the only changes from the Kilo run. Needs RUN.
source "$(dirname "$0")/env.sh"
for c in ${@:-PG}; do run_cell.sh $c glimmer-pi 150 400; done
tl.sh "ALL CELLS DONE"
