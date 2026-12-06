# source me. RUN must be set by the caller (run dir). Paths for the rocket-game experiment.
export ROCKET=$HOME/local-llm/rocket
export PYPROJ=${PYPROJ:-$(command -v python3.14)}   # a Python 3.14 interpreter for every harness script; never the system python
export ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
export PATH=$ROOT/bin:$ROCKET/tools/bin:$PATH   # shims/ (python3 -> 3.14) are put in front of this for the agent only, see run_agent.sh
export GODOT_BIN=$ROCKET/tools/bin/godot
export KILO_CONFIG=$ROOT/kilo-rocket.jsonc
export LOG=${RUN:-/tmp}/swap.log
reap() {  # kill leftover python/godot/node processes whose cwd is under the run dir (macOS names it "Python": use -i)
  for pid in $(pgrep -if 'python|godot|node' 2>/dev/null); do
    d=$(lsof -a -p $pid -d cwd -Fn 2>/dev/null | sed -n 's/^n//p')
    case "$d" in "$RUN"/*|"$ROCKET/runs"/*) kill $pid 2>/dev/null && tl.sh "reaped leftover pid $pid (cwd $d)";; esac
  done
}
