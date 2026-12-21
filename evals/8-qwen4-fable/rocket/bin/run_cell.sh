#!/bin/bash
# run_cell.sh G|PG fable-pi|fable-oc [wall_min] [tool_cap] : one experiment cell. Fresh clone of the base repo into $RUN/<cell>/work (refuses if it exists), preflight (untouched repo
# passes its own checks), check that llama-server answers with the Fable distill, run the agent (Pi for fable-pi, OpenCode for fable-oc) with a tool-call cap, an idle cap and a wall cap,
# then reap leftovers (only processes whose cwd is under $RUN), commit whatever is left, snapshot. Needs RUN. No retry after a cap/timeout.
set -u; source "$(dirname "$0")/env.sh"
TRACK=$1; MODEL=$2; MIN=${3:-120}; CAP=${4:-400}; IDLE=1200; CELL=$TRACK-$MODEL; T0=$(date +%s)
case $MODEL in fable-pi) AGENT=pi;; fable-oc) AGENT=opencode;; *) echo "bad model (fable-pi or fable-oc in this folder)"; exit 2;; esac
case $TRACK in G) BASE=$ROCKET/base-godot;; PG) BASE=$ROCKET/base-pygfx;; *) echo "bad track (G or PG only)"; exit 2;; esac
D=$RUN/$CELL; WORK=$D/work; [ ! -e "$WORK" ] || { echo "refusing: $WORK exists (use a new RUN)"; exit 1; }; mkdir -p "$D"
tl.sh "$CELL start (agent=$AGENT, wall cap ${MIN} min, tool cap $CAP, idle cap ${IDLE}s)"
git clone -q "$BASE" "$WORK" && git -C "$WORK" config user.name "rocket-run" && git -C "$WORK" config user.email "rocket-run@localhost" || { tl.sh "$CELL ABORT clone"; exit 1; }
if [ $TRACK = G ]; then
  cp -R "$BASE/node_modules" "$WORK/node_modules"; ( cd "$WORK" && npm test >"$D/preflight.log" 2>&1 && npm run godot:check >>"$D/preflight.log" 2>&1 ) || { tl.sh "$CELL ABORT preflight failed (see preflight.log)"; exit 1; }
else
  ( cd "$WORK" && uv venv -q --python 3.14 .venv && uv pip install -q --python .venv/bin/python -r python_game/requirements.txt && .venv/bin/python python_game/environment_check.py --render >"$D/preflight.log" 2>&1 ) || { tl.sh "$CELL ABORT preflight failed (see preflight.log)"; exit 1; }
  rm -rf "$WORK/python_game/artifacts"
fi
git -C "$WORK" status --short > "$D/preflight-status.txt"
tl.sh "$CELL preflight ok"
if [ $MODEL = fable-pi ] || [ $MODEL = fable-oc ]; then  # Qwen4 Fable-5 distill Q4_K_M on llama-server :8001 (see ../../server/): health check only, no swap; text only
  curl -sf -m 20 http://127.0.0.1:8001/v1/models | grep -q qwen4-fable || { tl.sh "$CELL ABORT llama-server/Fable not ready on :8001"; exit 1; }
  tl.sh "$CELL llama-server Fable ready (no swap)"
  # fable-pi: Pi with the provider "qwen4fable" from ../../pi/pi-models.json.example, thinking medium (the provider maps it to effort high: the chat template rejects medium).
  # fable-oc: OpenCode with provider "fable" from ../../opencode/opencode-rocket-fable (body.reasoning_effort "high").
  [ $MODEL = fable-pi ] && export PI_EXTRA="--provider qwen4fable --model qwen4-fable --thinking medium"
fi
PROMPT="$(cat ${PROMPT_FILE:-$ROOT/prompts/$TRACK.txt})"; PF="$D/agent.pid"; rm -f "$PF" "$PF".count "$PF".capped "$PF".idle
tl.sh "$CELL AGENT start"; T1=$(date +%s)
( cd "$WORK" && run_agent.sh $AGENT "$PF" $((MIN*60)) "$PROMPT" 2>"$D/agent.err" ) \
  | $PYPROJ $ROOT/bin/capwatch.py $CAP $IDLE "$PF" $AGENT | tee "$D/agent.jsonl" | $PYPROJ $ROOT/bin/summarize.py | sed "s/^/[$CELL] /" >> "$RUN/live.log"
RC=${PIPESTATUS[0]}; reap
WHY=finished; [ -e "$PF.capped" ] && WHY="CAPPED at tool call $(cat $PF.capped)"; [ -e "$PF.idle" ] && WHY="IDLE $(cat $PF.idle)s"; [ "$RC" = 124 ] && [ "$WHY" = finished ] && WHY="WALL-TIMEOUT"
CALLS=$(cat "$PF.count" 2>/dev/null || echo ?)
tl.sh "$CELL AGENT end exit=$RC why='$WHY' calls=$CALLS duration=$(( $(date +%s) - T1 ))s"
git -C "$WORK" add -A 2>/dev/null; git -C "$WORK" commit -q --allow-empty -m "end of run (harness commit of whatever was left)" 2>/dev/null
echo "$(git -C $WORK branch --show-current) $(git -C $WORK rev-parse --short HEAD)" > "$D/final-commit.txt"
mkdir -p "$D/snap"; rsync -a --exclude node_modules --exclude .venv --exclude .godot --exclude __pycache__ "$WORK/" "$D/snap/"
tl.sh "$CELL END $(cat $D/final-commit.txt) total=$(( $(date +%s) - T0 ))s"
