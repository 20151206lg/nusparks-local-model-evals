# Glimmer 1.5 picture check, 2026-12-20 (raw API, llama-server b13526 + BF16 mmproj, server effort high)
Prompt for both: "This is a screenshot of a rocket game I am building. Read out every piece of visible text exactly as it appears, then tell me if anything is wrong with the UI or the scene."
Answers copied verbatim from the operator session's tool output (the script printed them; they were not written to a file at the time).

## 1. ~/local-llm/rocket/runs/20261219-2329/PG-glimmer/shots-v3-animate-injected/3-flight.png
Script line: 245s, completion_tokens 3765, prompt_tokens 1192, prompt_per_second 111.0, predicted_per_second 16.1, reasoning chars 13832

### Visible text
Top to bottom, exactly as it appears — including the parts cut off by the edge of the screen:
```
e: flight
77.0
: 40.3
ide: 13.6 m
d: 23.2 m/s
```
There is no other visible text in the scene.
### What's wrong
**UI:**
- All of the HUD text is clipped off the left edge of the screen. Only the ends of the labels are visible.
- The last line is also clipped off the bottom edge.
- Because of that, the first two values — `77.0` and `40.3` — have no visible label or unit at all.
- The text is very large and takes up most of the left half of the screen, with no padding, panel, or margin from the screen edges.
**Scene:**
- The rocket looks like it's floating slightly above / disconnected from the ground — there's no shadow, launch pad, or clear contact point under its engine bells.
- The ground and sky are completely flat, untextured colors meeting at a hard horizon line.
- The HUD says the phase is `flight` with a speed of `23.2 m/s`, but the rocket is still upright on the ground with no engine exhaust.

## 2. ~/local-llm/rocket/runs/20261219-2329/G-glimmer/shots/1-ready.png
Script line: 221s, completion_tokens 3396, prompt_tokens 1192, prompt_per_second 112.4, predicted_per_second 16.1, reasoning chars 12885

### Visible text
**Top-left panel:**
```
ROCKET LAUNCH
Objective: reach 150 m above the pad (OrbitalRocket on DisplayPad)
Phase: READY
Altitude: 0.0 / 150 m
Vertical speed: 0.0 m/s
Time: 0.0 / 30 s
Fuel: 100 / 100
Heat: 0 / 100

Enter / Start: begin countdown · Hold Space: thrust · R / Retry: reset
Right-drag orbit · Scroll zoom · F reset view
```
**Centre of screen:**
```
READY
Press Enter or Start
```
**Bottom button:**
```
Start
```
### What's wrong
**Scene**
- **There are two rockets.** One is on the launch pad in the foreground, and an identical second one is standing on an orange disc on the empty ground in the background. The player can't tell which one is the playable rocket. That second one / orange ring looks like a debug/display object that should be hidden.
- The background rocket is overexposed, flat white, and has no visible shadow, unlike the rocket on the pad.
- The launch-pad slab looks like it's floating above the main ground plane, and the rest of the scene is a huge empty plane with no sky, terrain, or other detail.
**UI / readability**
- The top-left panel is very large and obscures the top of the active rocket on the pad and part of the launch tower.
- The central `READY / Press Enter or Start` text is crammed against the panel and overlaps the rocket/tower. The `S` in `Start` also looks orange because of the orange disc behind it.
- `READY` and the `Start` prompt are duplicated — `Phase: READY` is already in the panel, and you have both a central prompt *and* a separate `Start` button at the bottom.
- `Fuel` has a grey bar underneath it, but `Heat` doesn't have a matching bar, so the bar is ambiguous and both bars would look the same empty/full.
- The objective leaks internal object names to the player: `(OrbitalRocket on DisplayPad)`.
Overall the game state looks clear, but the duplicate rocket and the panel covering the launch vehicle make it look unfinished.

## 3. Through Pi (thinking low), same flight frame: 33.5 s wall, answer
```
e: flight
77.0
: 40.3
de: 13.6 m
d: 23.2 m/s
```
