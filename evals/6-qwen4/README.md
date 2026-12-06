# Eval 6: Qwen4-35B-A3B on Strata, one model on the tasks from evals 1 and 5 (RTB thinking off; rocket game thinking off, then medium with pictures on)

> **Read the safety section first.** These scripts run an autonomous coding agent with a shell and run code it wrote; use a disposable environment. Nothing here changes macOS services except `rocket/bin/run_cell.sh`'s Clover branch, which calls a `serve.sh` of yours (not included); the Qwen4 cells do not.

**Question:** how does Alibaba's Qwen4-35B-A3B (a 35B-parameter mixture model that uses about 3B parameters per token), packed by the Strata project as the 22.6 GB `Balanced` pack and served by Strata on a Mac, do on the ad-exchange task (thinking off) and on the rocket game in Godot and in Python with pygfx, first with thinking off and pictures off, then again at medium thinking with the picture reader on? One run per cell, one Mac: anecdotes.

## Setup

- Model: [`strata-engine/Qwen4-35B-A3B-Strata`](https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata), pack `Qwen4-35B-A3B-Balanced.strata` (22.64 GB) plus a lookup table every pack needs (11.52 GB), an optional draft file (0.38 GB) and the picture reader (0.89 GB): about 39 GB on disk. The page says Balanced picks the same next word as the original model 96.8% of the time on its 36 test prompts (the vendor's own test, not checked here). Base model Qwen/Qwen4-35B-A3B, Apache 2.0 per the Strata page as read on 2026-12-06; the exact revision was not recorded.
- Server: Strata 0.2.28 (Control 0.1.75.2; Qwen4 engine 0.1.75.1, Metal), updated from 0.2.22 the same day; commands in [`server/strata-launch.sh.example`](server/strata-launch.sh.example): 128K context, one request at a time, localhost only, no API key. Run 1: pictures off, effort off. Run 2: pictures on, server effort `high`, with the client asking for `medium` per request.
- Agent: Pi 1.5.2, `-nc`; model entry in [`server/pi-models.json.example`](server/pi-models.json.example). [`server/opencode.jsonc.example`](server/opencode.jsonc.example) is the config of a short OpenCode 2.4.1 smoke test (a tool call, thinking and an image attachment; not part of the results).
- Hardware: Apple M3 Max, 30-core GPU, 36 GB. Python 3.14 for the harness and the pygfx project, Godot 4.7.2, pygfx 0.18.0, rendercanvas 3.0.1, wgpu 0.33.0.
- Hosted assistants: Claude Code wrote the fix lists, probes and mutation checks and judged each round; the local model made every repair.

## Procedure

1. **Eval 1 (ad exchange), thinking off.** `bin/` is eval 5's RTB harness adapted for this model (`init_run.sh` needs `REPO` set to a git repository that holds a branch with eval 1's `TASK.md`; the runs used the Python 3.9 version of the spec, and the harness now points at a 3.14 one). Round 1: [`prompts/C1.txt`](prompts/C1.txt) with tools `read,edit,write`; then fix lists naming only demonstrated defects ([`prompts/R2.txt`](prompts/R2.txt), `R3.txt`) with `bash` enabled, in the same Pi session. After each round we ran the suite, the direct probe ([`accept/probe_rtb.py`](accept/probe_rtb.py)) and the put-the-bug-back check ([`accept/mutate_rtb.py`](accept/mutate_rtb.py)). Both are tied to the code this model wrote.
2. **Eval 3/5 (rocket game), Godot and pygfx.** [`rocket/`](rocket/) holds the harness as run: a `qwen4` target that only checks Strata is answering (no service swap), tracks `G` and `PG` only, a `python3` shim, and the probes with the two fixes described in [`results.md`](results.md). Set Pi's `defaultThinkingLevel` (`off` for run 1, `medium` for run 2), start Strata, then `rocket/bin/run_qwen4.sh G PG` and `run_accept.sh <cell>`. The pygfx base project is [`../5-inkling/pygfx-track/`](../5-inkling/pygfx-track/); the Godot project is private.

## Result in one screen

| Task | Result | Time, calls |
|---|---|---|
| Ad exchange, thinking off | Exchange correct after round 2; tests able to fail after round 3 (21 of 21 non-equivalent changes caught) | 19.7 min, 96 calls |
| Rocket game, Godot, thinking off, pictures off | Probe **5 of 11**: four checks gained, two the untouched project passes lost (the rocket sinks through the pad without thrust) | 9.7 min, 62 calls |
| Rocket game, pygfx, thinking off, pictures off | Controller 14 of 14; **app 0 of 9**: the loop hangs off an event rendercanvas 3.0.1 never emits | 12.9 min, 111 calls |
| Rocket game, **Godot, medium, pictures on** | **Probe 11 of 11** | 10.4 min, 40 calls |
| Rocket game, **pygfx, medium, pictures on** | Controller 14 of 14; **app 9 of 9**; all three milestones | 23.5 min, 136 calls |

Details, memory figures, our probe bugs and our mistakes: [`results.md`](results.md). Traps: [`../../docs/lessons.md`](../../docs/lessons.md) items 33-38.

## Safety

No sandbox here. Pi has no permission system, the shims block commands by name only, and the probes execute code the model wrote. Use a disposable environment. `server/` contains examples only.
