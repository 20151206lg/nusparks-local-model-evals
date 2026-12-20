#!/usr/bin/env python3
"""pg_real_window_check_pi.py SNAPSHOT : the real-window check for the second pygfx run (Pi, pictures on). Same idea as pg_real_window_check.py,
but this app registers its draw function only in `_interactive_loop()` (run under `if __name__ == "__main__":`), so the script schedules its
key events and then calls that function, which runs the app's own loop. Enter at 2 s, hold Space from 7 s to 14 s, release, print the
controller's phase, altitude, fuel and heat once a second until 20 s. Opens a window for about 20 seconds. Names (`app`, `app.canvas`,
`app.game.controller`, `_interactive_loop`) are this run's; adapt them.
Run it with the pygfx project's own Python 3.14 environment: <base-pygfx>/.venv/bin/python pg_real_window_check_pi.py <snapshot>"""
import os, sys, time, json
snap = os.path.abspath(sys.argv[1]); os.chdir(snap); sys.path.insert(0, os.path.join(snap, "python_game"))
import app
from rendercanvas.auto import loop
print("canvas class:", type(app.canvas).__module__, type(app.canvas).__name__, flush=True)
c = app.game.controller; log = []; t0 = time.time()
def send(t, k): app.canvas.submit_event({"event_type": t, "key": k, "modifiers": ()})
def sample():
    log.append((round(time.time() - t0, 1), c.phase, round(c.altitude, 2), round(c.fuel, 1), round(c.heat, 1)))
    loop.call_later(1.0, sample)
loop.call_later(0.5, sample)
loop.call_later(2.0, lambda: (send("key_down", "Enter"), send("key_up", "Enter")))
loop.call_later(7.0, lambda: send("key_down", " "))
loop.call_later(14.0, lambda: send("key_up", " "))
loop.call_later(20.0, lambda: (print(json.dumps(log), flush=True), os._exit(0)))
app._interactive_loop()
