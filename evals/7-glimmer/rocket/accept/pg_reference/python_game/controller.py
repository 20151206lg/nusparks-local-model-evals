"""Python port of the Godot reference game/scripts/rocket_launch/rocket_launch.gd (the user-verified checkpoint d6efd4d).
Used only as the oracle of the controller acceptance probe. Constants and order of checks as in the reference."""
import math
GRAVITY, THRUST_ACC, INIT_FUEL, BURN, MAXHEAT, HEATING, COOLING = 9.8, 30.0, 100.0, 20.0, 100.0, 35.0, 30.0
COUNTDOWN, LIMIT, TARGET = 3.0, 30.0, 150.0
def clamp(v, lo, hi): return max(lo, min(hi, v))
class Ref:
    def __init__(self): self.reset()
    def reset(self):
        self.countdown_left = COUNTDOWN; self.heat = 0.0; self.fuel = INIT_FUEL; self.vertical_speed = 0.0
        self.flight_time = 0.0; self.thrust_active = False; self.airborne = False; self.result_reason = ""
        self.base = 0.0; self.phase = "ready"
    @property
    def altitude(self): return self.base
    def start_countdown(self):
        if self.phase != "ready": return
        self.countdown_left = COUNTDOWN; self.phase = "countdown"
    def get_countdown(self):
        return str(int(math.ceil(self.countdown_left))) if self.phase == "countdown" else ""
    def advance(self, delta, thrust):
        delta = clamp(delta, 0.0, 0.05)
        if self.phase == "countdown":
            self.countdown_left -= delta
            if self.countdown_left <= 0.0: self.phase = "flight"
        elif self.phase == "flight": self._step(delta, thrust)
    def _step(self, d, thrust):
        if thrust and self.fuel > 0.0:
            self.fuel = clamp(self.fuel - BURN * d, 0.0, INIT_FUEL); self.heat = clamp(self.heat + HEATING * d, 0.0, MAXHEAT)
            self.vertical_speed += (THRUST_ACC - GRAVITY) * d; self.thrust_active = True
        else:
            self.heat = clamp(self.heat - COOLING * d, 0.0, MAXHEAT); self.vertical_speed -= GRAVITY * d; self.thrust_active = False
        self.base = clamp(self.base + self.vertical_speed * d, 0.0, 1000.0)
        self.airborne = self.airborne or self.altitude > 0.001
        self.flight_time += d
        if self.heat >= MAXHEAT: self._end("overheat")
        elif self.altitude <= 0.0 and self.airborne: self._end("ground_impact")
        elif self.flight_time >= LIMIT: self._end("time_limit")
        elif self.altitude >= TARGET: self._end("success")
    def _end(self, why):
        if self.phase == "result": return
        self.result_reason = why; self.phase = "result"


LaunchController = Ref
