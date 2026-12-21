"""LED and touch counter. Pin objects are passed in so this can be tested."""

class Led:
    def __init__(self, pin):
        self.pin = pin
        self.set("off")

    def set(self, state):
        self.state = state
        self.pin.value(1 if state == "on" else 0)

class TouchCounter:
    def __init__(self, pad, touch_at, release_at, samples=20):
        self.pad = pad
        self.touch_at = touch_at
        self.release_at = release_at
        # Median of several readings, taken with nobody touching the wire.
        readings = sorted(pad.read() for _ in range(samples))
        self.baseline = max(readings[samples // 2], 1)
        self.touched = False
        self.count = 0

    def sample(self):
        try:
            value = self.pad.read()
        except (OSError, ValueError):
            return  # one failed reading must not stop the server
        change = abs(value - self.baseline) / self.baseline
        if not self.touched and change > self.touch_at:
            self.touched = True
            self.count += 1
        elif self.touched and change < self.release_at:
            self.touched = False
