# Eval 8 results: Qwen4-35B-A3B Fable-5 coding distill (Q4_K_M), Pi and OpenCode, one run per task per tool, 20 December 2026

Everything below is one run per task and tool on one Mac (M3 Max, 36 GB), served by llama.cpp b13526 (see [`server/`](server/)). Times are agent time (the model working), not our probing time. "Probe" is our own direct check script; it is mine and can be wrong, which is why we ran each program ourselves when a probe result looked odd.

## Ad exchange (eval 1 task, Python 3.14 text)

| | Pi | OpenCode |
|---|---|---|
| Round 1 (no shell) | 3.3 min, 15 calls. 15 tests written, never run. **We ran them: 7 fail** (6 errors, 1 failure). Probe 17/43. | 4.5 min, 13 calls. 19 tests written, never run; they pass. Probe 40/43. |
| What was wrong | The model named a field `BidRequest.imps` and the exchange read `req.imp`, so every call raised AttributeError and the server dropped the connection. Behind the crash (found on a patched copy, probe 34/43): a hung partner held the request 3.0 s and the process 20 s; a 95 ms bid won 2 of 30 against the 90 ms deadline; with more impressions than partners one impression lost its bids (pool size = number of partners); a tie went to the partner listed first, not the one that answered first. The final report did not say that nothing had been run. | One defect: a bid arriving after the deadline could win (95 ms partner 10 of 30, 97 ms 2 of 30). The exchange waits on a semaphore with a timeout that overshoots by a few ms on this Mac, then reads whatever has been appended. It used daemon threads, one thread per partner, arrival-order ties and seat-from-partner already. |
| Round 2 (fix list, shell allowed) | 6.2 min, 26 calls. Five defects fixed; 18 tests; probe 41/43; changes that survived after round 2: the daemon flag, default tmax, non-positive price, a bid exactly at the floor, rounding (plus the equivalent one). | 4.9 min, 48 calls. Each arrival is timestamped and `arrived > deadline` is dropped; 21 tests, stable over 10 runs of ours; probe 42/43; mutations 16/23 (survivors: daemon flag, tie order, default tmax, non-positive price, bid at the floor, rounding, and the equivalent M12). |
| Round 3 (test gaps, tests only) | 2.5 min, 13 calls. 23 tests (the model reported 22); stable 10/10; **22/23** changes caught; probe 42/43. | 5.8 min, 14 calls. 27 tests; stable 10/10; **22/23** caught; probe 42/43. |
| Total | 12.0 min, 54 calls | 15.1 min, 75 calls |

- The 23rd change (an unknown-impression bid accepted by the exchange) changes nothing observable because the auction never reads it; we count it as equivalent in both runs.
- Probe H1 (HTTP answer under 115 ms with a hung partner) fails in both final versions: the exchange returns at about 96 ms median and the HTTP answer at about 100 ms (15 of 30 over 100). That is the platform timer overshoot ([`../../docs/lessons.md`](../../docs/lessons.md) item 39), not counted against either run. Probe H6 (junk impression entries) is outside the spec and was not counted.
- **Our mistakes.** The probe was written for the Pi run's API names. On the OpenCode code it stopped at `ImportError: cannot import name 'process_request'`; we wrote the adapter copies (same checks) before scoring, and checked the first adapter run's failures one by one (a `SeatBid.bids` vs `.bid` naming difference needed a second fix). The fix-list wording is ours and names only defects we demonstrated; a different wording could change round 2.

## Rocket game

| | Pi | OpenCode |
|---|---|---|
| Godot | 13.2 min, 68 calls. Probe 3/10 as shipped. The game node is added as a child of the Spaceport scene but `rocket_path = NodePath("OrbitalRocket")` resolves relative to the game node, where nothing of that name exists: `rocket`, `camera_rig` and the flame were null (shown with a debug script). Countdown and HUD ran; the rocket never moved. A copy with the two paths fixed (diagnostic only) scored 8/11, so the remaining failures were separate. Its own checks (`npm test` 18/18, scene check) passed. | 20.5 min, 99 calls. Probe 8/11 as shipped. Fails: ground impact not terminal, idle on the pad sinks to -198 m, time limit not terminal. `npm test` 18/18 and the scene check pass; it also captured a flight frame in a real window (we looked at it: a rocket at 53.6 m and a readable panel). The `npm` commands were refused by the deny list; it ran the node entry points instead. |
| pygfx, controller | 14/14 against our reference, frame by frame; 10 own tests | 14/14; 11 own tests |
| pygfx, app | `python python_game/app.py` raises `AttributeError: 'GlfwRenderCanvas' object has no attribute 'show'`. Its integration check (12 checks) never ran `main()`. In a scratch copy with `show()` removed, `canvas.closed` also did not exist, and then the manual loop died on an unhandled `wgpu DrawCancelled: Occluded` (not run down further). App probe 3/9: the three passes are the "nothing moves" cases. 9.4 min, 76 calls. | App probe 9/9 offscreen. **Real window: stays in the countdown.** The app calls `canvas.request_draw(_frame)` once and `_frame` never requests the next draw, so the simulation stepped 3 times in 8 s after Enter; with one added `canvas.request_draw()` at the end of `_frame` (scratch copy, diagnostic only) it stepped 60 times a second and reached flight in 2 s. Our offscreen probe cannot see this because it drives the draw loop itself. 24.0 min, 171 calls. |
| What the reports said | Godot: "all passing", visual check left to the owner. pygfx: manual play still required (the model cannot read images). | Godot: lists the commands it ran and the refused `npm` calls, visual acceptance pending a human. pygfx: numerical checks only, "the manual playtest remains for you". |

- Neither pygfx app was playable as shipped; the OpenCode one is one line away from working.
- The Pi run's 10 Godot checks and the OpenCode run's 11 differ by one check (`round_stops_after_win`) that [`g_probe.gd`](rocket/accept/g_probe.gd) only runs once some pulse policy wins; the failure causes matter more than the totals.
- **Our mistakes.** Early in the Pi runs we did not trust the 3/10 and 3/9 scores until we had run the apps ourselves (the probe was right both times). For the OpenCode pygfx app the first real-window run froze, and we counted `controller.advance` calls with a wrapper before calling it a defect, so that our driver's synthetic key events could not be the cause.

## Speeds and size (observations from single requests, not benchmarks)

Decode about 55 tokens per second, prefill about 210, the server process about 23.1 GB resident with 131,072 tokens of context.
