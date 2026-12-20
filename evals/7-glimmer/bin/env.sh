# source me after `source $ROOT/CURRENT.env`. Solo RTB test of one local model through Kilo (Muse Glimmer 1.5). reap() only kills Python processes whose cwd is inside THIS run's worktree $W.
export PYPROJ=${PYPROJ:-$(command -v python3.14)}   # a Python 3.14 interpreter for every harness script; never the system python
export ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
export W; : "${W:?source $ROOT/CURRENT.env (written by init_run.sh) first}"; : "${RUN:?source $ROOT/CURRENT.env first}"
case "$W" in "$RUN"/*) ;; *) echo "refusing: W must be inside RUN"; return 1 2>/dev/null || exit 1;; esac
export PATH=$ROOT/bin:$PATH
export LOG=$RUN/swap.log
reap() { for pid in $(pgrep -if 'python' 2>/dev/null); do d=$(lsof -a -p $pid -d cwd -Fn 2>/dev/null | sed -n 's/^n//p'); case "$d" in "$W"|"$W"/*) kill $pid 2>/dev/null && tl.sh "reaped leftover pid $pid (cwd $d)";; esac; done; }
