#!/bin/bash
# test_reap.sh : checks that reap() in env.sh refuses to clean up unless RUN is a real run directory. pgrep, lsof and kill are mocked: no real process is touched.
# The case it guards against: an empty RUN makes the pattern "$RUN"/* match /*, i.e. the working directory of every process.
set -u; HERE=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; fail=0
export PATH=$T/stub:$PATH; mkdir -p "$T/stub"; printf '#!/bin/sh\n:\n' > "$T/stub/tl.sh"; chmod +x "$T/stub/tl.sh"
source "$HERE/env.sh"
pgrep() { echo 4242; }
lsof() { printf 'p4242\nn/somewhere/else/entirely\n'; }       # a process whose cwd is NOT in any run dir
kill() { echo "KILLED $*" >> "$T/kills"; return 0; }
check() {  # name expected(0 = reap ran, 1 = refused) RUN-value
  : > "$T/kills"; RUN="$3"; reap >/dev/null 2>"$T/err"; rc=$?
  if [ "$rc" = "$2" ] && [ ! -s "$T/kills" ]; then echo "ok   $1"; else echo "FAIL $1 (rc=$rc, kills=$(wc -l < "$T/kills"))"; fail=1; fi
}
mkdir -p "$T/good/run1" "$T/nomarker/run2"; touch "$T/good/run1/.start"
check "empty RUN refuses" 1 ""
check "RUN=/ refuses" 1 "/"
check "RUN=/tmp (one part) refuses" 1 "/tmp"
check "relative RUN refuses" 1 "runs/x"
check "RUN without .start refuses" 1 "$T/nomarker/run2"
check "valid RUN, no process inside it: runs and kills nothing" 0 "$T/good/run1"
# and with a process whose cwd IS inside the run dir, a valid RUN kills it
lsof() { printf 'p4242\nn%s/work\n' "$T/good/run1"; }
: > "$T/kills"; RUN="$T/good/run1"; reap >/dev/null 2>&1
grep -q "KILLED 4242" "$T/kills" && echo "ok   valid RUN kills a process whose cwd is inside it" || { echo "FAIL valid RUN did not kill"; fail=1; }
exit $fail
