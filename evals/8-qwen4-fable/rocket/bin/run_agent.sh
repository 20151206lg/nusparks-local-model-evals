#!/bin/bash
# run_agent.sh kilo|pi|opencode PIDFILE SECS PROMPT : cwd = work dir. exec keeps the pid so capwatch can SIGTERM `timeout`.
echo $$ > "$2"; export PATH=$ROOT/shims:$PATH
if [ "$1" = pi ]; then   # PI_EXTRA from run_cell.sh selects the provider, model and thinking level
  exec timeout "$3" pi -nc --offline --mode json --session-dir "$RUN/pi-sessions" --tools read,bash,edit,write ${PI_EXTRA:-} -p "$4" </dev/null
elif [ "$1" = opencode ]; then
  # OpenCode 2.5: its own config dir (XDG_CONFIG_HOME) so a global config and plugins are not loaded; project config and Claude Code files ignored. The config sets automations:false
  # (OpenCode otherwise offers the model a scheduler that can run shell commands later) and carries the deny list. --archived keeps the session out of session lists.
  export XDG_CONFIG_HOME=$ROOT/../opencode/opencode-rocket-fable OPENCODE_DISABLE_PROJECT_CONFIG=1 OPENCODE_DISABLE_AUTOUPDATE=1 OPENCODE_DISABLE_FREE_MODELS=1 OPENCODE_DISABLE_MODELS_FETCH=1 OPENCODE_DISABLE_CLAUDE_CODE=1
  exec timeout "$3" opencode run --standalone --auto --archived --format json --title "rocket" -m fable/qwen4-fable "$4" </dev/null
elif [ "$1" = kilo ]; then
  exec timeout "$3" kilo run --dir "$PWD" --format json --title "rocket" "$4" </dev/null
fi
