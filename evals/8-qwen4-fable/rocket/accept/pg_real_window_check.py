#!/usr/bin/env python3
"""pg_real_window_check.py SNAPSHOT : run a pygfx app in a REAL window loop (the glfw backend) and drive it with real key events; print the
controller's phase and altitude once a second. Use it whenever pg_app_probe.py says an app "does nothing": the probe replaces the event loop,
so only a real loop tells you whether the app can run at all. Written after eval 7, where it showed an app stuck in its 3-second countdown
because its simulation ran only in a canvas "animate" event that rendercanvas 3.0.1 never emits (eval 6 lesson 36).
Opens a window for about 11 seconds. Names (module `app`, `app.game.controller`, `.phase`, `.altitude`) are the Glimmer run's; adapt them.
Run it with the pygfx project's own Python 3.14 environment: <base-pygfx>/.venv/bin/python pg_real_window_check.py <snapshot>"""
import os, sys, time, importlib, json
snap = os.path.abspath(sys.argv[1]); os.chdir(snap); sys.path.insert(0, snap); sys.path.insert(0, os.path.join(snap, "python_game"))
app = importlib.import_module("app")
from rendercanvas.auto import loop
print("canvas class:", type(app.canvas).__module__, type(app.canvas).__name__, flush=True)
c = app.game.controller; log = []
def send(t, k): app.canvas.submit_event({"event_type": t, "key": k, "modifiers": ()})
t0 = time.time()
def sample():
    log.append((round(time.time() - t0, 1), c.phase, round(c.altitude, 2))); loop.call_later(1.0, sample)
loop.call_later(0.5, sample)
loop.call_later(2.0, lambda: (send("key_down", "Enter"), send("key_up", "Enter")))   # start the countdown
loop.call_later(7.0, lambda: send("key_down", " "))                                   # hold thrust
loop.call_later(11.0, lambda: print(json.dumps(log), flush=True) or loop.stop())
loop.run()
