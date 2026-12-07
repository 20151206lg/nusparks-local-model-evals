# Results: Qwen4-35B-A3B Balanced on Strata 0.2.28, Pi, 6 December 2026

One run per cell, one Mac (Apple M3 Max, 36 GB). Times are agent time. "Rounds" count the first attempt. Anecdotes, not a ranking.

## Measured with thinking off (`bench/bench_qwen4.py` for decode, prefill and needle; `bench/toolcheck_qwen4.py` for the tool-call check; `bench/effort_check.py` and `bench/vision_check.py` for reasoning levels and pictures)

| | Qwen4 Balanced |
|---|---|
| decode, 3 runs of 400 tokens, end to end | 58-65 tok/s with Strata's automatic MTP draft (65-80% of drafts accepted); 53-55 tok/s with `--mtp off` |
| prefill | 169 tok/s at 13K tokens, 220 tok/s at 26K and at 51K |
| needle retrieval | correct at 13K, 26K and 51K tokens (not tried above that) |
| tool calls | 30 of 30 parsed, 0.6 s per round, 0 reasoning characters |
| memory | GPU 25.2 of 28.1 GiB at 128K; the engine warned "0 MiB of VRAM free ... decode can be several times slower"; macOS swap grew to 2.8 GB (thinking-off run) and 5.4 GB (pygfx cell, pictures on, ~110K tokens) |

## Ad exchange (eval 1), thinking off, Pi, one session continued across rounds

The task text at the time said "Python 3.9, standard library only" (the later runs use a 3.14 spec). Round 1 had `read,edit,write` only; later rounds had `bash`. Fix lists name only demonstrated defects (`prompts/R2.txt`, `R3.txt`). Probe and mutation checks in `accept/` are tied to this model's code.

| round | time / calls | result |
|---|---|---|
| 1 | 4.6 min / 27 | 18 tests, 4 fail; direct probe 24 of 36. D1: any partner past the deadline raises `TimeoutError` out of `as_completed`, so the server answers 500 (its own default 500 ms partner made every valid request we sent fail, with `tmax` between 25 and 100 ms). D2: the `with ThreadPoolExecutor` block waits for hung partners (3 s and 20 s). D3: the winning seat is guessed by splitting the bid id on "-bid-". The final report said "Task Complete" and listed deadline handling as confidently correct |
| 2 | 5.9 min / 30 | all three fixed (daemon threads, bounded join, seat from the partner object); 22 tests pass; probe 38 of 39 (the miss, a single-threaded HTTP server, is outside the spec). Mutation check: 13 of 21 non-equivalent changes caught; 8 gaps: the daemon flag (the test timed the call, not process exit), a bid just past the deadline, the 10 ms headroom, ties by arrival, the nurl substitution in the response, `deal_floor`, a non-positive price with a zero floor, the change from 4-place to 2-place rounding of the clearing price |
| 3 | 9.2 min / 39 | 44 tests pass (8 of 8 runs stable on Python 3.9, passes on 3.14); 21 of 21 non-equivalent changes caught. It added two test seams to production code (`_clock`, `_forced_arrivals`) to make deadline tests exact |

Totals: 3 rounds, 19.7 min, 96 tool calls. **Three demonstrated defects fixed and our direct checks passing (38 of 39, the miss outside the spec) after round 2; tests able to fail (21 of 21 non-equivalent put-back changes caught) after round 3.** That is a statement about our checks, not a proof that the exchange is correct. Pi's round 2 and 3 reports matched what we measured. Equivalent changes (not counted as gaps): `raise SystemExit` inside a worker thread, which Python ignores; and "second price at least the floor" after the floor filter already removed lower bids.
Our probe errors: it assumed fixed default partner names (the task does not fix them) and a strict 100 ms client-side bound (101 ms measured, HTTP overhead).

## Ad exchange (eval 1) again, medium thinking, pictures on, Pi, one session continued across rounds

Second run on the same task, later the same day. **Not the same conditions as the thinking-off run**: thinking medium, pictures on, Pi sampling 1.0 / 0.95 (was 0.7 / 0.8), and the task text asked for Python 3.14 (the thinking-off run's text said Python 3.9 and "no `match`"); the fix lists also differ, because the code differed. Probe and mutation check: `accept/probe_rtb_medium.py`, `accept/mutate_rtb_medium.py` (tied to this run's code); fix lists `prompts/R2m.txt`, `R3m.txt`.

| round | time / calls | result |
|---|---|---|
| 1 (`read,edit,write`) | 6.5 min / 20 | 20 tests, all pass (a separately written suite: the thinking-off run's round-1 suite had 4 failing tests, which says nothing about equal coverage); direct probe 37 of 40. One demonstrated defect: partners set to sleep 95 ms and 97 ms against a nominal 90 ms deadline each won 3 of 30 trials (0 of 30 at 105 ms), because arrival was never checked against the deadline (we did not measure the actual arrival times). Probe check A9 (calling the pure auction function with an unknown `impid`) is a design choice: the exchange filters those bids and its own check E12 passes. Its report's "least sure" list named real judgement calls (deal clamp, bid exactly at the floor, `${AUCTION_PRICE}` formatting) but not the late-bid defect |
| 2 (`+bash`, the one defect, `R2m.txt`) | 5.7 min / 10 | fixed (arrival checked inside the partner thread, plus a snapshot of the bid list), 22 tests, 7 of 7 runs stable, probe 38 of 40 (A9 again; `H1`, a client-side time bound of 115 ms, 100 ms plus 15 ms of slack, was hit at exactly 115: not a pass by the task's rule that handling stays under `tmax`). Mutation check: 15 of 21 put-back changes caught; 6 gaps: daemon flag, tie by arrival order, the 100 ms default `tmax`, a zero price with a zero floor, a bid exactly at the floor, rounding to 4 places |
| 3 (the 6 gaps, `R3m.txt`) | 2.5 min / 4 | 29 tests, 8 of 8 runs stable, **21 of 21 put-back changes caught, none surviving**; production code untouched (fake clock and fake thread inside the tests, a subprocess test for the exit hang) |

Totals: 3 rounds, 14.75 min, 34 tool calls (round 1: 4 reads, 11 writes, 5 edits; round 2: 4 edits, 6 bash; round 3: 2 edits, 2 bash), 76,647 thinking characters in 15 of 25 turns. **Defect fixed and our direct checks passing (38 of 40, the two misses explained above) after round 2; tests able to fail after round 3.** Compared with the thinking-off run (3 rounds, 19.7 min, 96 calls, round 1 with 4 failing tests and three demonstrated defects, 8 test gaps, two test-only hooks added to production code), the same two milestones came in the same rounds with fewer calls; with the changed conditions above, one run each, we cannot say why.

Timer note: on this Mac a bare `thread.join(timeout=0.090)` returns after about 100 ms (30 trials: min 91.4, median 100.1, max 100.1), so `Exchange.handle()` takes about 100 ms in process for `tmax` 100 in both runs' code (thinking-off run: median 100.1 ms over 30 requests; medium run: median 100, maximum 100.3): at the limit, not under it. The bare-join result suggests the timer is a main contributor, and it can let bids that arrive up to about 100 ms in before an arrival check; we did not test an exchange written to avoid `join`, so we cannot say it could not have stayed under.

## Rocket game

Same prompts, base projects, caps (90 min, 400 tool calls, 1200 s idle) and probes as evals 3 and 5. Godot probe: 10 checks plus an 11th that runs only if some policy wins (the untouched project scores 3, the reference 11). pygfx: controller probe against a Python port of the reference rules (14 checks) and an app probe that drives the running game with key events (9 checks).

| run | cell | time / calls | our acceptance | thinking, pictures |
|---|---|---|---|---|
| 1 | Godot | 9.7 min / 62 | **5 of 11** (the 11th check, "the round stops after a win", runs only when some input wins, so the untouched project's 3 is out of 10, and Qwen4's 5 is out of 11): gained four checks over the untouched project, lost two it passed (`reset_in_countdown_no_stale_launch`, `time_limit_is_terminal`). `altitude += velocity * delta` has no floor before liftoff, so without thrust the rocket sinks (-198 m after 5 s, -4,417 m at the time limit) | off, pictures off |
| 1 | pygfx | 12.9 min / 111 (88 bash) | controller 14 of 14, own tests 18, **app 0 of 9**: the app's `main()` registers its loop as `rendercanvas.EventType.animate` and a no-op draw function; in rendercanvas 3.0.1 `animate` is never emitted, so in a real window nothing updates or renders. Its "10 of 10 integration checks" call `game._on_key_down(...)` and `game.render()` directly and bypass the window loop | off, pictures off |
| 1 | Panda3D (a dropped track, run by mistake) | 6.1 min / 53 | controller 14 of 14, app 9 of 9 after fixing our probe (below); an upright 30 m grey card cuts through the pad in a rendered frame | off, pictures off |
| 2 | **Godot** | **10.4 min / 40** | **11 of 11**; npm test 18 of 18, `godot:check` ok. Rendered frames: HUD, thrust flame, overheat loss and retry work; the rocket stands on a separate disc away from the tower and the result text overlaps the HUD panel | medium, pictures on; 56,753 thinking characters in 19 of 37 turns; 0 reads of an image |
| 2 | **pygfx** | **23.5 min / 136** (81 bash) | controller 14 of 14, own tests 14, **app 9 of 9** (liftoff at frame 185, 83.48 m under continuous thrust, a pulse policy wins at 149.7 m); finished all three milestones. Cosmetic: the launch complex model carries its own second rocket and the flying one sits on a separate disc | medium, pictures on; 121,500 thinking characters in 58 of 131 turns; **17 reads of an image** (its own HUD debugging frames, then its ready, flight, result, overheat and reset frames) |

**Several things changed between run 1 and run 2**: thinking off to medium, pictures off to on, and Pi's sampling settings (temperature 0.7 and top-p 0.8 in run 1, 1.0 and 0.95 in run 2, the values the model's makers recommend for thinking off and on; the model entry's `reasoning` flag changed from false to true with them). Each run is also a separate draw, so the difference cannot be attributed. In the Godot cell the agent never opened an image, so it did not use what was in a picture; we cannot rule out that the other changes mattered there.

Other models on these tasks (their own evals): Inkling 2 Mini Godot 11 of 11 in 41 min / 63 calls (Pi, medium); Inkling with OpenCode on pygfx app 9 of 9 at the time cap (135 calls, last milestone not reached); Clover on pygfx controller 4 of 14, app 0 of 9; Clover, MoVA and Bonsai on Godot 3 of 10 (the untouched project's score).

## Our probe bugs, found while scoring

1. `rocket/accept/p_app_scenario.py` (Panda3D; not included in the folder, since the track was dropped) used `getTightBounds()` without an argument, which is in the PARENT's space, so a rocket moved through an ancestor looked frozen and scored 0 of 8 until fixed to world space. Mutated copies (thrust ignored; rocket never moved) fail the fixed probe.
2. `rocket/accept/pg_app_scenario.py` found the canvas at import but never called the app's entry point, so an app that registers `canvas.request_draw(game.draw)` only inside `main()` was driven through rendercanvas's no-op draw function and scored 0 of 9 ("no rocket object"). It now calls `main()` (and the other entry names) when no draw function was registered. Checked after the change: the reference app still 9 of 9, the run-1 app that really never animates still 0 of 9, a thrust-ignored mutant of the run-2 app fails.

## Our other mistakes

- We started the Panda3D cell although Panda3D had been dropped; the owner caught it and we ran pygfx.
- `init_run.sh` did not export `RUN`, so its first timeline write failed (the run was fine).
- A `run_cell.sh` edit left unquoted parentheses in an `echo`, so the first run-2 launch ended at once with "ALL CELLS DONE" and no cell; fixed and restarted.
- The controller-probe fallback in `run_accept.sh` sat inside a comment and never ran.
- A single-sample comparison of reasoning levels was noisy (xhigh produced less than high), so we took three samples: low 876 characters on average, medium 2,858, high 2,622. `medium` thinks clearly more than `low`; whether Strata maps it to its own level or to `high` is not established.
