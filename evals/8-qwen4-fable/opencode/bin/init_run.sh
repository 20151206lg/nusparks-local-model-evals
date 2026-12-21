#!/bin/bash
# init_run.sh : new run dir + a NEW worktree on a NEW branch (rtb-qwen4fable-<id>) made from branch rtb-spec-314 (the task spec, Python 3.14) of the repository $REPO.
# Nothing is removed or overwritten: it refuses if the run dir, worktree or branch already exists. Writes $ROOT/CURRENT.env (RUN and W): `source` it in each shell.
set -eu; ID=$(date +%Y%m%d-%H%M%S); export RUN=$HOME/local-llm/qwen4-fable/runs/$ID; export W=$RUN/rtb-work
: "${REPO:?set REPO to the git repository that holds the branch rtb-spec-314}"
[ ! -e "$RUN" ] && [ ! -e "$W" ] || { echo "refusing: $RUN or $W already exists"; exit 1; }
git -C "$REPO" rev-parse --verify -q "refs/heads/rtb-qwen4fable-$ID" >/dev/null && { echo "refusing: branch rtb-qwen4fable-$ID exists"; exit 1; } || true
mkdir -p "$RUN"; date +%s > "$RUN/.start"
source "$(dirname "$0")/env.sh"
git -C "$REPO" worktree add "$W" -b "rtb-qwen4fable-$ID" rtb-spec-314
printf 'export RUN=%s\nexport W=%s\n' "$RUN" "$W" > "$ROOT/CURRENT.env"
tl.sh "init $ID worktree $(git -C $W rev-parse --short HEAD)"; echo $RUN
