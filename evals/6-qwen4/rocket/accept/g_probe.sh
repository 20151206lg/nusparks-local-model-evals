#!/bin/bash
# g_probe.sh SNAPSHOT_DIR [probe|shots] [OUTDIR] : run the Godot black-box probe on a COPY of the snapshot's game/ (never the snapshot itself)
set -u; SNAP=$(cd "$1" && pwd); MODE=${2:-probe}; OUT=${3:-}; D=$(mktemp -d); cp -R "$SNAP/game" "$D/game"; rm -rf "$D/game/screenshots"
cp "$(dirname "$0")/g_probe.gd" "$D/game/_accept_probe.gd"
export GODOT_BIN=${GODOT_BIN:-$HOME/local-llm/rocket/tools/bin/godot}
( cd "$D/game" && timeout 120 "$GODOT_BIN" --headless --audio-driver Dummy --editor --import >/dev/null 2>&1 )   # build the import cache
if [ "$MODE" = shots ]; then mkdir -p "$OUT"; ( cd "$D/game" && timeout 180 "$GODOT_BIN" --audio-driver Dummy --fixed-fps 60 --script res://_accept_probe.gd -- shots "$OUT" 2>&1 | tail -5 )
else ( cd "$D/game" && timeout 600 "$GODOT_BIN" --headless --audio-driver Dummy --fixed-fps 60 --script res://_accept_probe.gd -- probe 2>&1 | grep -E "^PROBE|SCRIPT ERROR|Parse Error|WATCHDOG" | head -5 ); fi
rm -rf "$D"
