#!/usr/bin/env python3
"""pg_real_window_check_fable.py SNAPSHOT : real-window check for the Qwen4 Fable-5 distill's pygfx app. The app runs its own loop in `app.main()` (glfw.poll_events + game.draw),
so this script runs main() itself on the main thread and drives it from a helper thread: Enter at 2 s, hold Space 7 s to 14 s, release, print the controller's
phase / altitude / fuel / heat once a second until 20 s. Opens a window for about 20 seconds. Names (`app.game`, `game.canvas`, `main`) are this run's; adapt them.
Run with the pygfx project's Python 3.14 environment: <base-pygfx>/.venv/bin/python pg_real_window_check_fable.py <snapshot>"""
import os, sys, time, json, threading
snap = os.path.abspath(sys.argv[1]); os.chdir(snap); sys.path.insert(0, os.path.join(snap, "python_game"))
import app
g = app.game; c = g.controller
print("canvas class:", type(g.canvas).__module__, type(g.canvas).__name__, flush=True)
log = []; t0 = time.time()
def send(t, k): g.canvas.submit_event({"event_type": t, "key": k, "modifiers": ()})
def driver():
    sched = [(2.0, lambda: (send("key_down", "enter"), send("key_up", "enter"))), (7.0, lambda: send("key_down", "space")), (14.0, lambda: send("key_up", "space"))]
    i = 0
    while time.time() - t0 < 20.0:
        t = time.time() - t0
        while i < len(sched) and t >= sched[i][0]: sched[i][1](); i += 1
        log.append((round(t, 1), c.phase, round(c.altitude, 2), round(c.fuel, 1), round(c.heat, 1))); time.sleep(1.0)
    print(json.dumps(log), flush=True); os._exit(0)
threading.Thread(target=driver, daemon=True).start()
if os.environ.get("DIAG_BYPASS_MAIN"):   # diagnostic only: main() raises AttributeError (canvas.show / canvas.closed do not exist in this rendercanvas); drive the app's draw with rendercanvas's own loop
    from rendercanvas.auto import loop
    g.canvas.request_draw(g.draw); loop.run()
else:
    app.main()
