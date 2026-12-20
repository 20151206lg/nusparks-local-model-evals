# Eval 7: Muse Glimmer 1.5 30B (NVFP4) on llama.cpp with Kilo, one model on the tasks from evals 1 and 6 (ad exchange and rocket game, one run each)

> **Read the safety section first.** These scripts run an autonomous coding agent with a shell and run code it wrote; use a disposable environment. The scripts do not change macOS services; they only check that llama-server answers on :8000.

**Question:** how does Meta's Muse Glimmer 1.5 (a dense 30B-parameter model; Hugging Face tag Apache 2.0), run as the 16.36 GB NVFP4 file from Unsloth on a 36 GB Mac, do on the ad-exchange task and on the rocket game in Godot and in Python with pygfx, with the Kilo coding agent? One run per task, text only (no pictures).

**This is not a controlled comparison with eval 6 (Qwen4).** The agent (Kilo, not Pi), the server (llama.cpp, not Strata), the reasoning effort (high, not medium), the wall cap (150 minutes, not 90) and pictures (off, not on) all differ.

## Setup

- Model: [`unsloth/Muse-Glimmer-1.5-30B-GGUF`](https://huggingface.co/unsloth/Muse-Glimmer-1.5-30B-GGUF), file `Muse-Glimmer-1.5-30B-NVFP4.gguf` (16.36 GB), converted from Meta's NVFP4 checkpoint. Text only. We also benchmarked the 15.69 GB `UD-Q4_K_XL` file (speed only, below) and then deleted it.
- Server: llama.cpp **b13526** (commit d2413cefa; the macOS arm64 release file, digest compared before use), commands in [`server/llama-server.sh.example`](server/llama-server.sh.example) and [`server/com.glimmer.server.plist.example`](server/com.glimmer.server.plist.example): 131,072-token context, one request at a time, `--reasoning-effort high` as the server default, localhost only, no API key. Builds b12063, b12387 and b12887 cannot load the file (`unknown pre-tokenizer type: 'inkling2'`).
- Agent: Kilo CLI 7.10.0 with the run configs [`kilo-noshell.jsonc`](kilo-noshell.jsonc), [`kilo-shell.jsonc`](kilo-shell.jsonc) and [`rocket/kilo-rocket.jsonc`](rocket/kilo-rocket.jsonc). Kilo's own prompt with its tool definitions is about 20,800 tokens.
- Hardware: Apple M3 Max, 30-core GPU, 36 GB. Python 3.14 for the harness and the pygfx project, Godot 4.7.2, pygfx 0.18.0, rendercanvas 3.0.1, wgpu 0.33.0.
- Hosted assistants: Claude Code wrote the fix lists, probes and mutation checks and judged each round; the local model made every repair.

## Procedure

Prerequisites (macOS, bash): the server above, Kilo, Python 3.14 (`PYPROJ` points at it), git, uv, GNU `timeout` on the PATH, and for the rocket cells Godot 4.7.2 and two base projects. **You cannot replay the Godot cell**: its base project is private. The pygfx base project is in [`../5-inkling/pygfx-track/`](../5-inkling/pygfx-track/) (see eval 6's README for how to set it up). Paths default to `$HOME/local-llm/...`; read the `env.sh` files first. **Run harness scripts with `bash`, not zsh**: `env.sh` finds its folder from `$BASH_SOURCE`, which is empty in zsh and sets `ROOT` to the wrong folder. Pass absolute prompt paths: `round.sh` changes into the worktree before it reads the prompt.

1. **Ad exchange (eval 1).** `export REPO=<a git repository with a branch named rtb-spec-314 that holds eval 1's TASK.md under pi-k2-rtb/>`, `export PYPROJ=<python 3.14>`, run `bin/init_run.sh`, then `bash -c 'source CURRENT.env && source bin/env.sh && bin/round.sh 1 $ROOT/prompts/C1.txt noshell 90 300 1200'` (round number, prompt, mode, wall minutes, tool-call cap, idle seconds). Round 1 uses `noshell`: the bash tool stays defined and every command but `ls` is refused (see the first attempt in [`results.md`](results.md) for why the tool must not be removed). Rounds 2 and 3 use `shell` and continue the same Kilo session with the fix lists [`prompts/R2g.txt`](prompts/R2g.txt) and [`R3g.txt`](prompts/R3g.txt), each naming only defects we had demonstrated. After each round we ran the suite, the direct probe (`cd $W/pi-k2-rtb && $PYPROJ $ROOT/accept/probe_glimmer.py`) and the put-the-bug-back check (`accept/mutate_glimmer.py <path to pi-k2-rtb> <python>`). Both are tied to the code this model wrote.
2. **Rocket game, Godot and pygfx.** [`rocket/`](rocket/) holds the harness as run (Kilo, tracks `G` and `PG`, a `python3` shim). `rocket/bin/init_run.sh` creates a run directory (`source` the `CURRENT.env` it writes), start llama-server, then `rocket/bin/run_glimmer.sh G PG` and `rocket/bin/run_accept.sh G-glimmer` / `PG-glimmer` (add `shots` to render frames). Then run **[`rocket/accept/pg_real_window_check.py`](rocket/accept/pg_real_window_check.py)** on the pygfx snapshot: it is the only check here that uses a real window loop.

## Result in one screen

| Task | Result | Time, calls |
|---|---|---|
| Ad exchange, round 1 (no shell) | 15 tests pass; direct probe 53 of 55 (the seat came from the bid, not the partner); its tests caught 14 of 24 put-back changes | 26 min, 26 calls |
| Ad exchange, round 2 | Seat fixed by the exchange; probe 55 of 55; 17 tests | 7 min, 19 calls |
| Ad exchange, round 3 | 27 tests, stable over 5 runs; probe 55 of 55; **24 of 24** put-back changes caught | 15 min, 15 calls |
| Rocket game, Godot | **Probe 11 of 11**; the project's 18 tests and scene check pass | 28 min, 50 calls |
| Rocket game, pygfx | Controller 14 of 14; its own 18 tests pass; **app 3 of 9: in a real window the game never leaves the countdown** | 51 min, 89 calls |

Details, speeds, our mistakes: [`results.md`](results.md). Traps: [`../../docs/lessons.md`](../../docs/lessons.md) items 40-43.

## Safety

No sandbox here. The Kilo run configs allow bash except a deny list (a denied command is refused; an `ask` would end a `kilo run`), and the probes execute code the model wrote. The shims (`shims/`, `rocket/shims/`) replace some command names (`curl`, `pkill`, `killall`, `sudo`, `ssh`, `scp`, package installers and a few others) with stand-ins that refuse to run, placed first on the agent's PATH. That blocks those names only: a shell built-in such as `kill`, or a full path, gets past it. What the scripts do on your machine, so you can judge them: `bin/init_run.sh` creates a run directory, a git worktree and a branch in `$REPO`; `reap()` in the two `env.sh` files sends SIGTERM to any Python (and, in the rocket harness, Godot and Node) process, matched by name and working directory, whose working directory is inside the current run; `capwatch.py` sends SIGTERM to the agent process and, after 10 seconds, SIGKILL to it and its child processes; `rocket/bin/run_cell.sh` clones the base project into `$RUN/<cell>/work` and refuses if that exists. `rocket/accept/pg_real_window_check.py` opens a window for about 11 seconds. Run everything as a user that can lose its files, with nothing important in the working directory.
