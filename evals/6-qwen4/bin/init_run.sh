#!/bin/bash
# init_run.sh : new run dir + fresh worktree of branch rtb-spec-314 (the task spec, Python 3.14; rtb-spec is the archived 3.9 spec) in $W
set -eu; export RUN; ID=$(date +%Y%m%d-%H%M); RUN=$HOME/local-llm/qwen4/runs/$ID; mkdir -p "$RUN"; date +%s > "$RUN/.start"
source "$(dirname "$0")/env.sh"; mkdir -p $(dirname $W)
git -C $REPO worktree remove --force "$W" 2>/dev/null || true
git -C $REPO branch -D rtb-qwen4 2>/dev/null || true
git -C $REPO worktree add "$W" -b rtb-qwen4 rtb-spec-314
echo "export RUN=$RUN" > $ROOT/CURRENT.env
tl.sh "init $ID worktree $(git -C $W rev-parse --short HEAD)"; echo $RUN
