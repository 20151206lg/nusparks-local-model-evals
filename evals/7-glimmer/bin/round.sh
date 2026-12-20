#!/bin/bash
# round.sh N PROMPT_FILE MODE [wall_min] [tool_cap] [idle_s] : Kilo round N in $W (Muse Glimmer 1.5 on :8000). MODE = noshell (round 1: the bash tool stays defined but every command except `ls` is refused, as TASK.md says there is no shell) or shell.
# N=1 starts a fresh Kilo session (its id goes to $RUN/kilo-session); N>1 continues it (FRESH=1: new session). Caps (wall, tool calls, idle) are enforced from outside. Needs RUN.
set -u; source "$(dirname "$0")/env.sh"; N=$1; PF_PROMPT=$2; MODE=$3; MIN=${4:-90}; CAP=${5:-300}; IDLE=${6:-1200}; T0=$(date +%s)
D=$RUN/r$N; [ ! -e "$D/agent.jsonl" ] || { echo "refusing: round $N already has $D/agent.jsonl (use a new RUN, or move it away)"; exit 1; }; mkdir -p "$D"; PF="$D/agent.pid"; rm -f "$PF" "$PF".count "$PF".capped "$PF".idle
SESS=(); [ "$N" != 1 ] && [ -z "${FRESH:-}" ] && SESS=(--session "$(cat $RUN/kilo-session)")
tl.sh "r$N START mode=$MODE wall=${MIN}m cap=$CAP idle=${IDLE}s prompt=$(basename $PF_PROMPT)"
( cd "$W" && export PATH=$ROOT/shims:$PATH KILO_CONFIG=$ROOT/kilo-$MODE.jsonc && exec sh -c 'echo $$ > "$0"; exec "$@"' "$PF" timeout $((MIN*60)) kilo run --dir "$W" --format json --title "r$N" ${SESS[@]+"${SESS[@]}"} "$(cat $PF_PROMPT)" </dev/null 2>"$D/agent.err" ) \
  | $PYPROJ $ROOT/bin/capwatch.py $CAP $IDLE "$PF" kilo | tee "$D/agent.jsonl" | $PYPROJ $ROOT/bin/summarize_kilo.py | sed -l "s/^/[r$N] /" >> "$RUN/live.log"
RC=${PIPESTATUS[0]}; reap
[ "$N" = 1 ] && $PYPROJ -c "import json;print(json.loads(open('$D/agent.jsonl').readline())['sessionID'])" > "$RUN/kilo-session" 2>/dev/null
WHY=finished; [ -e "$PF.capped" ] && WHY="CAPPED at tool call $(cat $PF.capped)"; [ -e "$PF.idle" ] && WHY="IDLE $(cat $PF.idle)s"; [ "$RC" = 124 ] && [ "$WHY" = finished ] && WHY="WALL-TIMEOUT"
tl.sh "r$N END exit=$RC why='$WHY' calls=$(cat $PF.count 2>/dev/null || echo ?) duration=$(( $(date +%s) - T0 ))s"
git -C "$W" add -A 2>/dev/null; git -C "$W" -c user.name=rtb-run -c user.email=rtb-run@localhost commit -q --allow-empty -m "round $N (harness commit)"
mkdir -p "$D/snap"; rsync -a --exclude .git --exclude __pycache__ "$W/" "$D/snap/"
tl.sh "r$N committed $(git -C $W rev-parse --short HEAD)"
