# source me after `source $ROOT/CURRENT.env`. Solo RTB test of one local model through Pi (Qwen4 Fable-5 distill). reap() only kills Python processes whose cwd is inside THIS run's worktree $W.
export PYPROJ=${PYPROJ:-$(command -v python3.14)}   # a Python 3.14 interpreter for every harness script; never the system python
export ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
export W; : "${W:?source $ROOT/CURRENT.env (written by init_run.sh) first}"; : "${RUN:?source $ROOT/CURRENT.env first}"
case "$W" in "$RUN"/*) ;; *) echo "refusing: W must be inside RUN"; return 1 2>/dev/null || exit 1;; esac
export PATH=$ROOT/bin:$PATH
export LOG=$RUN/swap.log
_run_ok() {  # refuse to clean up unless RUN is a real run directory: an empty RUN would turn the match below into /* (every process)
  case "${RUN:-}" in /?*/?*) ;; *) echo "reap: refusing, RUN is empty or not an absolute path of two or more parts" >&2; return 1;; esac
  [ -d "$RUN" ] && [ -f "$RUN/.start" ] || { echo "reap: refusing, $RUN is not a run directory (init_run.sh writes its .start marker)" >&2; return 1; }
}
reap() {  # best effort: SIGTERM python processes whose cwd is the worktree $W or inside it
  _run_ok || return 1; case "${W:-}" in "$RUN"/?*) ;; *) echo "reap: refusing, W is not inside RUN" >&2; return 1;; esac
  for pid in $(pgrep -if 'python' 2>/dev/null); do d=$(lsof -a -p $pid -d cwd -Fn 2>/dev/null | sed -n 's/^n//p'); case "$d" in "$W"|"$W"/*) kill $pid 2>/dev/null && tl.sh "reaped leftover pid $pid (cwd $d)";; esac; done
}
