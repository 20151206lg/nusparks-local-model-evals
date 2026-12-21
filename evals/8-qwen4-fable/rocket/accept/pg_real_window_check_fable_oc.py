#!/usr/bin/env python3
"""pg_real_window_check_fable_oc.py SNAPSHOT : real-window check for the OpenCode run's pygfx app (module-level `canvas`, `controller`, `main()` = rendercanvas loop.run()).
Imports the app, drives it from a helper thread through canvas.submit_event (Enter at 2 s, hold Space 7 s to 14 s; space is the key " "), prints the controller's phase / altitude /
fuel / heat once a second until 20 s, while app.main() runs on the main thread. Opens a window for about 20 seconds.
Run with the pygfx project's Python 3.14: <base-pygfx>/.venv/bin/python pg_real_window_check_fable_oc.py <snapshot>"""
import os, sys, time, json, threading
snap = os.path.abspath(sys.argv[1]); os.chdir(snap); sys.path.insert(0, os.path.join(snap, "python_game"))
import app
c = app.controller
print("canvas class:", type(app.canvas).__module__, type(app.canvas).__name__, flush=True)
log = []; t0 = time.time()
def send(t, k): app.canvas.submit_event({"event_type": t, "key": k, "modifiers": ()})
def driver():
    sched = [(2.0, lambda: (send("key_down", "Enter"), send("key_up", "Enter"))), (7.0, lambda: send("key_down", " ")), (14.0, lambda: send("key_up", " "))]
    i = 0
    while time.time() - t0 < 20.0:
        t = time.time() - t0
        while i < len(sched) and t >= sched[i][0]: sched[i][1](); i += 1
        log.append((round(t, 1), c.phase, round(c.altitude, 2), round(c.fuel, 1), round(c.heat, 1))); time.sleep(1.0)
    print(json.dumps(log), flush=True); os._exit(0)
threading.Thread(target=driver, daemon=True).start()
app.main()
