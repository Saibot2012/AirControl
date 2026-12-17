"""
One Euro Filter (Casiez, Roussel & Vogel, CHI 2012).

Adaptive smoothing: heavy when the signal moves slowly (kills jitter),
light when it moves fast (kills lag).

    f = OneEuroFilter(min_cutoff=1.0, beta=0.01)
    smoothed = f(value, t)        # t in seconds

Tuning, in this order:
  1. Hold your hand still. Lower min_cutoff until the jitter is gone.
  2. Move fast. Raise beta until the lag is gone.
"""
import math


def _alpha(cutoff, dt):
    # Turns a cutoff frequency (Hz) into a smoothing factor for this frame.
    tau = 1.0 / (2 * math.pi * cutoff)
    return 1.0 / (1.0 + tau / dt)


class OneEuroFilter:
    def __init__(self, min_cutoff=1.0, beta=0.01, d_cutoff=1.0):
        self.min_cutoff = min_cutoff
        self.beta = beta
        self.d_cutoff = d_cutoff
        self.x_prev = None
        self.dx_prev = 0.0
        self.t_prev = None

    def __call__(self, x, t):
        if self.x_prev is None:              # first sample: nothing to smooth yet
            self.x_prev, self.t_prev = x, t
            return x

        dt = t - self.t_prev
        if dt <= 0:                           # duplicate timestamp: keep the last output
            return self.x_prev

        # 1. How fast is the signal moving? (smoothed, so speed itself isn't jittery)
        dx = (x - self.x_prev) / dt
        a_d = _alpha(self.d_cutoff, dt)
        dx_hat = a_d * dx + (1 - a_d) * self.dx_prev

        # 2. Faster movement -> higher cutoff -> less smoothing.
        cutoff = self.min_cutoff + self.beta * abs(dx_hat)

        # 3. Ordinary exponential smoothing, with this frame's alpha.
        a = _alpha(cutoff, dt)
        x_hat = a * x + (1 - a) * self.x_prev

        self.x_prev, self.dx_prev, self.t_prev = x_hat, dx_hat, t
        return x_hat
