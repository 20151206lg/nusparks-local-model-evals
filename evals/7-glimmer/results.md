# Results: Muse Glimmer 1.5 30B (NVFP4) on llama.cpp b13526, Kilo, 19-20 December 2026

One run per task, one Mac, text only. Anecdotes, not a benchmark, and not a controlled comparison with eval 6 (different agent, server, reasoning effort, wall cap and pictures).

## Measured speed (llama-bench b13526, `-ngl 99 -fa 1 -p 512,4096 -n 64 -r 2`, M3 Max 36 GB)

| File | Size | Prefill, 512 tokens | Prefill, 4,096 | Decode |
|---|---|---|---|---|
| NVFP4 | 15.22 GiB | 162.6 tok/s | 152.6 | 16.8 tok/s |
| UD-Q4_K_XL | 14.60 GiB | 161.4 | 142.0 | 13.9 |

In use through Kilo the server log showed decode of about 14 to 15 tokens per second and prompt processing of about 130 to 165. llama-server's resident memory was 17.1 GB. macOS swap was 1.5 GB of 3 GB at the one check we made, partway through the pygfx run. We did not compare the two files' answer quality. Meta's and Unsloth's pages recommend Q4_K for Macs and NVFP4 for Blackwell GPUs; NVFP4 loaded and gave correct code and a valid tool call on this Mac (one coding question and one tool call checked by hand, before the runs).

## Ad exchange (eval 1), Kilo, one session continued across rounds

First attempt (kept, not counted): round 1 stopped after 12.5 minutes and 4 tool calls with an HTTP 500 from the server (`The model produced output that does not match the expected peg-native format`). **Our setup caused it.** For the no-shell round we had removed the bash tool from the run config. The model asked for it anyway six times (`to=bash<|message|><atem:function_calls>`), llama-server treats a call to an undeclared tool as unparseable output, and Kilo gave up. The fix was to keep the tool and refuse every command but `ls`, the way the earlier Clover run was set up (where bash was refused call by call). The task prompt did not change.

| Round | Time, calls | Result |
|---|---|---|
| 1 (no shell) | 26.7 min, 26 | `rtb/` (5 modules), 3 test files, a README; **15 tests pass** on Python 3.14. Direct probe **53 of 55**. Already right: daemon threads, bids arriving after the deadline dropped (95, 97 and 105 ms partners against a 90 ms deadline: 0 of 30 won each), one shared deadline passed to every partner, a hung 3-second partner, process exit with a 20-second partner still sleeping, deal rules, status codes, odd JSON bodies. **One defect:** the seat in the response was whatever the bid said, so a partner whose bids had no seat came back as seat `""` and a bid claiming another partner's name kept it (the default partners set their own seat, which hid it). Its tests caught **14 of 24** put-back changes |
| 2 (+ bash, seat fix) | 7.0 min, 19 | The exchange stamps each bid with the producing partner's name. 17 tests; probe 55 of 55 |
| 3 (nine test gaps) | 15.2 min, 15 | 27 tests, stable over 5 runs; probe 55 of 55; the put-back check caught **24 of 24** (one of them, "arrival order reversed", needed a pattern change because round 2 had moved the line; we checked that one by hand) |

The put-back check (`accept/mutate_glimmer.py`) puts one bug back into a copy and runs the tests. In round 1 it survived: non-daemon threads, late bids accepted, no 10 ms headroom, arrival order reversed, default tmax 1000, per-partner deadlines instead of a shared one, a price of zero accepted, a bid equal to the floor dropped, rounding to 2 places, and the later of two equal bids winning. The probe has 55 checks of its own and is not the same set as eval 6's (40), so counts are not comparable across evals.

## Rocket game, Kilo, caps 150 minutes and 400 tool calls

| Cell | Time, calls | Our acceptance |
|---|---|---|
| Godot | 27.9 min, 50 (14 bash, 14 edit, 11 read) | Probe **11 of 11**; `npm test` 18 of 18 and `godot:check` pass. Frames rendered by our script: a display panel, READY text, the launch complex, a "launch failed: overheated" screen with a Retry button. Oddities: a second rocket stands on an orange disc beside the complex, and the result message overlaps the display panel. The model wrote about 20,000 output tokens in total (Kilo reports no separate thinking count) |
| pygfx | 51.1 min, 89 (52 bash) | Controller **14 of 14** against our reference; its own 18 tests pass (12 controller, 6 integration); **app 3 of 9**. Its report said all three milestones were met. In a real window (below) the game never leaves the countdown. About 33,000 output tokens in total |

**Real-window check** (`rocket/accept/pg_real_window_check.py`, glfw backend, key events sent to the real canvas, controller sampled every second): `ready` at 1.3 s; Enter at 2 s gives `countdown` at 2.3 s; `countdown` is still the phase at 10.3 s, with altitude 0.0 throughout. The countdown should last 3 seconds. Cause: the app advances its simulation only in a canvas `animate` handler, and rendercanvas 3.0.1 never emits that event (the only two lines that would are commented out; eval 6 lesson 36). The model's integration tests send `animate` events themselves (`game.submit_event({"event_type": "animate", ...})`), so they pass. This is the same failure as eval 6's thinking-off pygfx run. If `animate` events are fed by hand the game plays, but its on-screen text is huge and cut off at the left edge (`gfx.Text`, `font_size=1.6`, attached to the camera; the model's own saved frames look the same, and it could not see them: the run was text only and its report says "This session has no image input").

## Our mistakes, found while scoring

1. **A probe "fix" that was wrong (caught before publishing).** The pygfx probe first gave 3 of 9. We assumed the probe was at fault because it never sent `animate` events, made it send them, got 9 of 9, and committed that. We had read the two commented-out lines in `rendercanvas/base.py` as live code. The real-window run above showed the app frozen, so we reverted the probe change (back to eval 6's version) and kept the wrong run's files. We had checked the changed probe on a working reference app, a working Qwen4 app and a thrust-ignored copy, but not on the known-frozen app from eval 6.
2. **The no-shell setup** removed the bash tool (above).
3. **Harness slips.** Our first two round-1 launches ended after one second with 0 tool calls: a relative prompt path (the script changes directory first), then zsh instead of bash resolving `$ROOT` wrongly. Our first rocket launch aborted at the server step because the helper that stops other llama-server models waited for port 8000 to free up while Glimmer itself held it. `live.log` lags the agent's real progress (`sed` without `-l`); read `agent.jsonl`.
4. **Not measured:** whether NVFP4 and Q4_K_XL differ in answer quality, how much of Glimmer's output was thinking, what DFlash drafting would add (we did not try it), and anything about pictures or video.
