# Eval 8: a Qwen4-35B-A3B coding fine-tune ("Fable-5 distill", Q4_K_M) through Pi and through OpenCode, on the tasks from evals 1 and 6 (ad exchange and rocket game, one run each per tool)

> **Read the safety section first.** These scripts run an autonomous coding agent with a shell and run code it wrote; use a disposable environment. The scripts do not change macOS services; they only check that llama-server answers on :8001.

**Question:** how does a third-party fine-tune of Qwen4-35B-A3B on coding traces (22.0 GB Q4_K_M file, text only) do on the ad-exchange task and on the rocket game in Godot and in Python with pygfx, and does the coding tool change the outcome when the weights, server and tasks stay the same? We ran every task once through **Pi** and once through **OpenCode**.

**This is not a controlled comparison, with eval 6 (Qwen4 Balanced) or between the two tools.** Different weights from eval 6; the two tool runs differ in more than the tool: Pi's provider entry sends temperature 1.0 and top-p 0.95 while our OpenCode config sets no sampling settings (we did not capture request bodies, so what OpenCode sends by default is unconfirmed; llama-server's defaults applied otherwise); the tools' own prompts and tool sets differ (in the ad-exchange round 1, OpenCode could also use `glob` and `grep`, Pi could not); the OpenCode config's deny list blocks `npm`, `npx` and `uv` commands (inherited from an earlier run) and Pi's runs had no deny list (only `PATH` shims that stand in for a few commands), which cost the OpenCode Godot run the project's `npm` commands (it called the node entry points instead); our probes had to be adapted to the names the OpenCode run chose (below). One run per task per tool: anecdotes.

## Setup

- Model: [`banyohavlusu23/Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF`](https://huggingface.co/banyohavlusu23/Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF), file `...-Q4_K_M.gguf` (22.0 GB). Per its model card: a third-party 1-epoch BF16 LoRA fine-tune of `Qwen/Qwen4-35B-A3B` on 400 trajectories from a dataset whose card names "Fable 5" as the teacher (we did not check the dataset or the claim); license badge Apache 2.0, linking to the base model's page. It needs a separate engram table (`--ple`); we used an 11.5 GB one from our Strata install.
- Server: llama.cpp **b13526**, command and digests in [`server/llama-server.sh.example`](server/llama-server.sh.example). 131,072 tokens of context, one request at a time. Text only: no picture reader exists for this file, so the model could not look at screenshots in any run.
- Pi 1.5.2 with the provider entry in [`pi/pi-models.json.example`](pi/pi-models.json.example) (thinking level medium, which that entry maps to the template's "high").
- OpenCode 2.5.1 with the run configs in [`opencode/opencode-rtb1-fable/`](opencode/opencode-rtb1-fable/) (ad-exchange round 1, no shell) and [`opencode/opencode-rocket-fable/`](opencode/opencode-rocket-fable/) (later rounds and the games). `body.reasoning_effort` is `high`. **Two traps:** OpenCode 2.5 offers the model `automation_*` tools (a scheduler that can run shell commands later), so the configs set `"automations": false`; and it also lists `opencode_worktree_*` tools, which a `policies` entry did not hide (a permission deny did hide `opencode_worktree_list`; we did not confirm the other two).
- Hardware: Apple M3 Max, 30-core GPU, 36 GB. Python 3.14, Godot 4.7.2, pygfx 0.18.0, rendercanvas 3.0.1, wgpu 0.33.0.
- Hosted assistants: Claude Code wrote the fix lists, probes and mutation checks and judged each round; the local model made every repair. Codex, a second hosted assistant, reviewed the draft post and this folder before publication.

## Procedure

**As in eval 7, the harness here is adapted from the one we ran, not a copy of it** (local paths removed, our launcher replaced by a health check, a refusal to reuse an existing run directory in the rocket scripts). The ad-exchange scripts are our originals with the local interpreter paths replaced.

1. **Ad exchange (eval 1).** The 3.14 task text: apply [`../7-glimmer/prompts/TASK-python-3.14.patch`](../7-glimmer/prompts/TASK-python-3.14.patch) to `../1-rtb-single-agent/TASK.md` and commit it on a branch named `rtb-spec-314` of a repository `$REPO`. Round 1 prompt [`prompts/C1.txt`](prompts/C1.txt), read/edit/write only (Pi `--tools read,edit,write`; OpenCode with the shell denied). Then we probed the code and wrote a fix list naming only demonstrated defects: Pi [`pi/prompts/R2f.txt`](pi/prompts/R2f.txt), [`R3f.txt`](pi/prompts/R3f.txt); OpenCode [`opencode/prompts/R2oc.txt`](opencode/prompts/R2oc.txt), [`R3oc.txt`](opencode/prompts/R3oc.txt). Run: `REPO=... PYPROJ=... pi/bin/init_run.sh`, `source` the `CURRENT.env` it writes, then `pi/bin/round.sh N PROMPT TOOLS` or `opencode/bin/round_oc.sh N PROMPT`.
2. **Direct probes and the change-one-rule check.** [`pi/accept/probe_qwen4fable.py`](pi/accept/probe_qwen4fable.py) (43 checks) and [`mutate_qwen4fable.py`](pi/accept/mutate_qwen4fable.py) (23 one-line changes) are tied to the Pi run's names. **The spec does not fix the Python names**, and the OpenCode run chose others, so [`opencode/accept/probe_qwen4fable_oc.py`](opencode/accept/probe_qwen4fable_oc.py) and [`mutate_qwen4fable_oc.py`](opencode/accept/mutate_qwen4fable_oc.py) are adapter copies: same 43 checks and 23 rules, glue changed. A first run of the Pi probe on the OpenCode code stopped on an import error; the adapter is why we have a score at all.
3. **Rocket game, Godot and pygfx.** [`rocket/`](rocket/) (tracks `G` and `PG`; cell models `fable-pi` and `fable-oc`): `rocket/bin/init_run.sh`, `source` the `CURRENT.env` it writes, then `rocket/bin/run_fable_pi.sh G PG` or `run_fable_oc.sh G PG`, then `run_accept.sh <cell>`. You need the two base projects from eval 3. For the pygfx app, [`rocket/accept/pg_real_window_check_fable.py`](rocket/accept/pg_real_window_check_fable.py) (the Pi run's names) and [`pg_real_window_check_fable_oc.py`](rocket/accept/pg_real_window_check_fable_oc.py) (the OpenCode run's names) run the real window.

## Result in one screen

| Task | Pi | OpenCode |
|---|---|---|
| Ad exchange, round 1 (no shell) | 15 tests written, never run: **7 fail**; direct probe **17 of 43**: every request raised an error and the server dropped the connection (the model named a field `imps` and read `imp`) | 19 tests written, never run: all pass; probe **40 of 43** (one real defect: a bid arriving after the deadline can win) |
| Ad exchange, round 2 | Five defects fixed (they had been hidden behind the crash); 18 tests; probe 41 of 43 | One defect fixed; 21 tests; probe 42 of 43 |
| Ad exchange, round 3 | Tests only; 23 tests; **22 of 23** changes caught (the 23rd changes nothing observable); probe 42 of 43 | Tests only; 27 tests; **22 of 23** caught; probe 42 of 43 |
| Ad exchange, agent time | 12.0 min, 54 calls | 15.1 min, 75 calls |
| Rocket game, Godot | Probe **3 of 10**: the rocket never moves (a wrong node path made the rocket, camera and flame null); its own tests passed | Probe **8 of 11**: the rocket flies and a pulse policy wins; three checks fail (no ground clamp, ground impact and time limit not terminal). 20.5 min, 99 calls (Pi: 13.2 min, 68) |
| Rocket game, pygfx | Controller 14 of 14, app probe 3 of 9 (the passes are the "nothing moves" cases): **`python python_game/app.py` crashes on launch** (`'GlfwRenderCanvas' object has no attribute 'show'`). 9.4 min, 76 calls | Controller 14 of 14, app probe 9 of 9 offscreen: **in a real window the game stays in the countdown** (the simulation stepped 3 times in 8 s). 24.0 min, 171 calls |

Details, our mistakes and the numbers behind them: [`results.md`](results.md). Traps: [`../../docs/lessons.md`](../../docs/lessons.md) items 47-52.

## Safety

No sandbox here. Round 1 of the ad exchange allows no shell (Pi: tools limited to read/edit/write; OpenCode: shell denied); later rounds and the games allow a shell with, for OpenCode, a deny list that does not isolate the network (a command we did not deny can still reach it), and the probes execute code the model wrote. Run it in a throwaway account or VM.
