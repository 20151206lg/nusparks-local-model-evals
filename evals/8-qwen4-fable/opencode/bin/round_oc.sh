#!/bin/bash
# Qwen4 Fable-5 distill via OpenCode 2.x (llama-server on :8001 must already be running, see ../../server/; effort high set in the config body, the template rejects medium).
# round_oc.sh N PROMPT_FILE [wall_min] [tool_cap] [idle_s] : OpenCode round N in $W. Round 1 uses the no-shell config (read/edit/write, plus glob/grep/MCP-list tools),
# rounds 2+ the shell config; N>1 continues the session id saved by round 1 in $RUN/oc-session.txt. Caps are enforced from outside. Needs RUN.
set -u; source "$(dirname "$0")/env.sh"; N=$1; PF_PROMPT=$(cd "$(dirname "$2")" && pwd)/$(basename "$2"); MIN=${3:-60}; CAP=${4:-300}; IDLE=${5:-900}; T0=$(date +%s)
D=$RUN/r$N; [ ! -e "$D/agent.jsonl" ] || { echo "refusing: round $N already has $D/agent.jsonl"; exit 1; }; mkdir -p "$D"; PF="$D/agent.pid"; rm -f "$PF" "$PF".count "$PF".capped "$PF".idle
if [ "$N" = 1 ]; then CFG=$ROOT/opencode-rtb1-fable; SESS=""; else CFG=$ROOT/opencode-rocket-fable; SESS="--session $(cat "$RUN/oc-session.txt")"; fi
tl.sh "r$N START (OpenCode) cfg=$(basename $CFG) wall=${MIN}m cap=$CAP idle=${IDLE}s prompt=$(basename $PF_PROMPT)"
( cd "$W" && export PATH=$ROOT/shims:$PATH XDG_CONFIG_HOME=$CFG OPENCODE_DISABLE_PROJECT_CONFIG=1 OPENCODE_DISABLE_AUTOUPDATE=1 OPENCODE_DISABLE_FREE_MODELS=1 OPENCODE_DISABLE_MODELS_FETCH=1 OPENCODE_DISABLE_CLAUDE_CODE=1 \
  && exec sh -c 'echo $$ > "$0"; exec "$@"' "$PF" timeout $((MIN*60)) opencode run --standalone --auto --archived --format json --title "rtb-r$N" -m fable/qwen4-fable $SESS "$(cat $PF_PROMPT)" </dev/null 2>"$D/agent.err" ) \
  | $PYPROJ $ROOT/bin/capwatch.py $CAP $IDLE "$PF" opencode | tee "$D/agent.jsonl" | $PYPROJ $ROOT/bin/summarize.py | sed -l "s/^/[r$N] /" >> "$RUN/live.log"
RC=${PIPESTATUS[0]}; reap
if [ "$N" = 1 ]; then $PYPROJ -c "
import json,sys
for l in open('$D/agent.jsonl'):
    try: d=json.loads(l)
    except Exception: continue
    if d.get('sessionID'): print(d['sessionID']); break" > "$RUN/oc-session.txt"; tl.sh "r1 session $(cat $RUN/oc-session.txt)"; fi
WHY=finished; [ -e "$PF.capped" ] && WHY="CAPPED at tool call $(cat $PF.capped)"; [ -e "$PF.idle" ] && WHY="IDLE $(cat $PF.idle)s"; [ "$RC" = 124 ] && [ "$WHY" = finished ] && WHY="WALL-TIMEOUT"
tl.sh "r$N END exit=$RC why='$WHY' calls=$(cat $PF.count 2>/dev/null || echo ?) duration=$(( $(date +%s) - T0 ))s"
git -C "$W" add -A 2>/dev/null; git -C "$W" -c user.name=rtb-run -c user.email=rtb-run@localhost commit -q --allow-empty -m "round $N (harness commit)"
mkdir -p "$D/snap"; rsync -a --exclude .git --exclude __pycache__ "$W/" "$D/snap/"
tl.sh "r$N committed $(git -C $W rev-parse --short HEAD)"
