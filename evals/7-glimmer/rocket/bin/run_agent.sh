#!/bin/bash
# run_agent.sh kilo PIDFILE SECS PROMPT : cwd = work dir. exec keeps the pid so capwatch can SIGTERM `timeout`.
echo $$ > "$2"; export PATH=$ROOT/shims:$PATH
if [ "$1" = kilo ]; then
  exec timeout "$3" kilo run --dir "$PWD" --format json --title "rocket" "$4" </dev/null
fi
