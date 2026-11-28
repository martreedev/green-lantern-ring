"""Check the ledTick / ledWrite fade maths used in lantern_audio.ino.

Run:  python test_fade.py
"""
import random

FADE_MS, DUTY_MAX = 900, 1023
PULSE_MIN, PULSE_RATE = 160, 260


def led_write(level):
    return (level * level * level) >> 14          # cubic gamma, as in the sketch


class Fade:
    def __init__(self):
        self.level = self.target = self.goal = self.frm = 0
        self.t0 = self.hold_until = 0
        self.fade_ms = FADE_MS
        self.pulse = False

    def flicker(self, now, rnd):                   # flicker()
        r = rnd.randrange(100)
        if r < 20:                                 # deep surge down
            self.target, self.fade_ms = rnd.randrange(PULSE_MIN, PULSE_MIN + 50), PULSE_RATE
        elif r < 45:                               # snap back to full
            self.target, self.fade_ms = 255, PULSE_RATE // 2
        else:                                      # shimmer just under full
            self.target, self.fade_ms = rnd.randrange(205, 256), PULSE_RATE
        self.hold_until = now + rnd.randrange(0, 90)

    def tick(self, now, rnd=None):                 # ledTick()
        if self.target != self.goal:               # new fade
            self.frm, self.goal, self.t0 = self.level, self.target, now
        if self.level == self.goal:
            if self.pulse and now - self.hold_until >= 0:
                self.flicker(now, rnd)
            return
        span = self.goal - self.frm
        full = abs(span) * self.fade_ms // 255
        el = now - self.t0
        self.level = self.goal if el >= full else self.frm + span * el // full


def ramp_ms(dt, frm, to):
    """Milliseconds to go frm -> to, ticking every dt ms."""
    f = Fade()
    f.level, f.frm, f.goal, f.target, t = frm, frm, frm, to, 0
    while f.level != to:
        t += dt
        f.tick(t)
        assert t < 10 * FADE_MS, f"fade stalled at {f.level} with dt={dt}"
    return t


# gamma stays in range and never goes backwards
assert led_write(0) == 0 and led_write(255) <= DUTY_MAX, led_write(255)
assert all(led_write(v) <= led_write(v + 1) for v in range(255))
assert led_write(255) > DUTY_MAX * 0.98, "full brightness should be ~full duty"

# full fade takes FADE_MS at any tick rate (6 / 12 ms match the audio loop)
for dt in (1, 5, 6, 12, 25, 50):
    for frm, to in ((0, 255), (255, 0)):
        got = ramp_ms(dt, frm, to)
        assert abs(got - FADE_MS) <= dt + 4, f"dt={dt} {frm}->{to}: {got} ms, want ~{FADE_MS}"

# the trap: idling at target must not bank up time and jump on the next fade
f = Fade()
for t in range(0, 10000, 12):
    f.tick(t)                                      # 10 s idle at level 0, target 0
f.target = 255
f.tick(10000 + 12)
assert f.level <= 255 * 12 // FADE_MS + 1, f"jumped to {f.level} after idling"

# a target change mid-fade is picked up, and overshoot never happens
f = Fade()
f.target = 255
t = 0
while f.level < 128:
    t += 12
    f.tick(t)
peak = f.level                                     # wherever the tick actually landed
f.target = 40
while f.level != 40:
    t += 12
    f.tick(t)
    assert 40 <= f.level <= peak, f.level

# the flicker: 60 s held, must stay inside the band and keep moving
rnd = random.Random(1)
f = Fade()
f.level = f.frm = f.goal = f.target = 255          # arrives here off the charge-up fade
f.pulse = True
seen, changes = set(), 0
last = f.level
for t in range(0, 60000, 12):
    f.tick(t, rnd)
    assert PULSE_MIN <= f.level <= 255, f"flicker left the band at {f.level}"
    seen.add(f.level)
    if f.level != last:
        changes += 1
        last = f.level
assert len(seen) > 60, f"only {len(seen)} distinct levels -- not erratic"
assert changes > 60000 / 12 / 4, f"only {changes} changes in 60 s -- too static"

# releasing mid-flicker: one clean fade to black, no flicker branch left running
f.pulse = False
f.fade_ms = FADE_MS
f.target = 0
start, t = f.level, 60000
while f.level:
    t += 12
    f.tick(t, rnd)
    assert 0 <= f.level <= start, f.level
    assert t < 60000 + 10 * FADE_MS, "fade-out stalled"
# 2 ticks of slack: the fade starts one tick after the target change
assert abs((t - 60000) - start * FADE_MS // 255) <= 28, t - 60000

print("fade maths ok")
