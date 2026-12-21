#!/bin/bash
# Qwen4 Fable-5 distill via Pi (llama-server on :8001 must already be running, see ../../server/); --thinking medium is mapped to effort high in models.json (the template rejects medium).
# round.sh N PROMPT_FILE TOOLS [wall_min] [tool_cap] [idle_s] : Pi round N in $W. N=1 starts a fresh session; N>1 continues it (-c).
# Caps (wall, tool calls, idle) are enforced from outside. stdin from /dev/null (Pi blocks without it). Needs RUN.
set -u; source "$(dirname "$0")/env.sh"; N=$1; PF_PROMPT=$(cd "$(dirname "$2")" && pwd)/$(basename "$2"); TOOLS=$3; MIN=${4:-60}; CAP=${5:-300}; IDLE=${6:-900}; T0=$(date +%s)
D=$RUN/r$N; [ ! -e "$D/agent.jsonl" ] || { echo "refusing: round $N already has $D/agent.jsonl (use a new RUN, or move it away)"; exit 1; }; mkdir -p "$D"; PF="$D/agent.pid"; rm -f "$PF" "$PF".count "$PF".capped "$PF".idle
CONT=""; [ "$N" != 1 ] && [ -z "${FRESH:-}" ] && CONT="-c"   # FRESH=1: start a new Pi session even for round N>1
tl.sh "r$N START tools=$TOOLS wall=${MIN}m cap=$CAP idle=${IDLE}s prompt=$(basename $PF_PROMPT)"
( cd "$W" && export PATH=$ROOT/shims:$PATH && exec sh -c 'echo $$ > "$0"; exec "$@"' "$PF" timeout $((MIN*60)) pi -nc --offline --provider qwen4fable --model qwen4-fable --thinking medium --mode json --session-dir "$RUN/pi-sessions" $CONT --tools "$TOOLS" -p "$(cat $PF_PROMPT)" </dev/null 2>"$D/agent.err" ) \
  | $PYPROJ $ROOT/bin/capwatch.py $CAP $IDLE "$PF" pi | tee "$D/agent.jsonl" | $PYPROJ $ROOT/bin/summarize.py | sed -l "s/^/[r$N] /" >> "$RUN/live.log"
RC=${PIPESTATUS[0]}; reap
WHY=finished; [ -e "$PF.capped" ] && WHY="CAPPED at tool call $(cat $PF.capped)"; [ -e "$PF.idle" ] && WHY="IDLE $(cat $PF.idle)s"; [ "$RC" = 124 ] && [ "$WHY" = finished ] && WHY="WALL-TIMEOUT"
tl.sh "r$N END exit=$RC why='$WHY' calls=$(cat $PF.count 2>/dev/null || echo ?) duration=$(( $(date +%s) - T0 ))s"
git -C "$W" add -A 2>/dev/null; git -C "$W" -c user.name=rtb-run -c user.email=rtb-run@localhost commit -q --allow-empty -m "round $N (harness commit)"
mkdir -p "$D/snap"; rsync -a --exclude .git --exclude __pycache__ "$W/" "$D/snap/"
tl.sh "r$N committed $(git -C $W rev-parse --short HEAD)"
