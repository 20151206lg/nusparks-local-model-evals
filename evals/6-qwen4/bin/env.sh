# source me. RUN must be set (run dir). Solo RTB test of one local model through Pi.
export PYPROJ=${PYPROJ:-$(command -v python3.14)}   # a Python 3.14 interpreter for every harness script; never the system python
: "${REPO:?set REPO to the git repository that holds the branch with the task spec (rtb-spec-314)}"
export ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
export W=${W:-$HOME/local-llm/qwen4/rtb-work}
export PATH=$ROOT/bin:$PATH
export LOG=$RUN/swap.log
reap() { for pid in $(pgrep -if 'python' 2>/dev/null); do d=$(lsof -a -p $pid -d cwd -Fn 2>/dev/null | sed -n 's/^n//p'); case "$d" in "$W"|"$W"/*) kill $pid 2>/dev/null && tl.sh "reaped leftover pid $pid (cwd $d)";; esac; done; }
