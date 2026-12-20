#!/bin/bash
# round.sh N PROMPT_FILE MODE [wall_min] [tool_cap] [idle_s] : Pi round N in $W with Muse Glimmer 1.5 (:8000, `serve.sh glimmer` first), thinking high
# (the server effort the Kilo run got). MODE = noshell (tools read,edit,write,bash, but Pi's shell is bin/noshell.sh: only `ls` runs) or shell (real bash).
# N=1 starts a fresh session; N>1 continues it (-c; FRESH=1: new session). Caps (wall, tool calls, idle) are enforced from outside. stdin from /dev/null.
set -u; source "$(dirname "$0")/env.sh"; N=$1; PF_PROMPT=$(cd "$(dirname "$2")" && pwd)/$(basename "$2"); MODE=$3; MIN=${4:-90}; CAP=${5:-300}; IDLE=${6:-1200}; T0=$(date +%s)
D=$RUN/r$N; [ ! -e "$D/agent.jsonl" ] || { echo "refusing: round $N already has $D/agent.jsonl (use a new RUN, or move it away)"; exit 1; }; mkdir -p "$D"; PF="$D/agent.pid"; rm -f "$PF" "$PF".count "$PF".capped "$PF".idle
CONT=""; [ "$N" != 1 ] && [ -z "${FRESH:-}" ] && CONT="-c"
case $MODE in
  # noshell: models.json gets only the glimmer provider (the agent can read this folder)
  noshell) AGENTDIR=$RUN/pi-agent-noshell; mkdir -p "$AGENTDIR"; $PYPROJ -c "import json,sys; m=json.load(open(sys.argv[1])); json.dump({'providers': {'glimmer': m['providers']['glimmer']}}, open(sys.argv[2],'w'), indent=2)" ~/.pi/agent/models.json "$AGENTDIR/models.json"; ln -sfn ~/.pi/agent/extensions "$AGENTDIR/extensions"; ln -sfn ~/.pi/agent/bin "$AGENTDIR/bin"
           $PYPROJ -c "import json,sys; s=json.load(open(sys.argv[1])); s['shellPath']=sys.argv[2]; json.dump(s,open(sys.argv[3],'w'),indent=2)" ~/.pi/agent/settings.json "$ROOT/bin/noshell.sh" "$AGENTDIR/settings.json"
           export PI_CODING_AGENT_DIR=$AGENTDIR;;
  shell) unset PI_CODING_AGENT_DIR;;
  *) echo "MODE must be noshell or shell"; exit 2;;
esac
tl.sh "r$N START mode=$MODE wall=${MIN}m cap=$CAP idle=${IDLE}s prompt=$(basename $PF_PROMPT)"
( cd "$W" && export PATH=$ROOT/shims:$PATH && exec sh -c 'echo $$ > "$0"; exec "$@"' "$PF" timeout $((MIN*60)) pi -nc --offline --mode json --session-dir "$RUN/pi-sessions" $CONT --provider glimmer --model muse-glimmer-1.5-30b --thinking high --tools read,edit,write,bash -p "$(cat $PF_PROMPT)" </dev/null 2>"$D/agent.err" ) \
  | $PYPROJ $ROOT/bin/capwatch.py $CAP $IDLE "$PF" pi | tee "$D/agent.jsonl" | $PYPROJ $ROOT/bin/summarize.py | sed -l "s/^/[r$N] /" >> "$RUN/live.log"
RC=${PIPESTATUS[0]}; reap
WHY=finished; [ -e "$PF.capped" ] && WHY="CAPPED at tool call $(cat $PF.capped)"; [ -e "$PF.idle" ] && WHY="IDLE $(cat $PF.idle)s"; [ "$RC" = 124 ] && [ "$WHY" = finished ] && WHY="WALL-TIMEOUT"
tl.sh "r$N END exit=$RC why='$WHY' calls=$(cat $PF.count 2>/dev/null || echo ?) duration=$(( $(date +%s) - T0 ))s"
git -C "$W" add -A 2>/dev/null; git -C "$W" -c user.name=rtb-run -c user.email=rtb-run@localhost commit -q --allow-empty -m "round $N (harness commit)"
mkdir -p "$D/snap"; rsync -a --exclude .git --exclude __pycache__ "$W/" "$D/snap/"
tl.sh "r$N committed $(git -C $W rev-parse --short HEAD)"
