"""Monte Carlo model of breaking copper nanocontacts and of the measurement chain.

Added in 2026; not part of the original experiment. It generates synthetic
conductance traces of a contact that breaks in steps of the conductance
quantum, passes them through the same electronics as the experiment
(bias voltage, transimpedance amplifier, noise, amplifier oscillation) and
builds the conductance histogram, so that we can ask which measurement
conditions would have resolved the quantized steps.
"""
from dataclasses import dataclass

import numpy as np

E_CHARGE = 1.602176634e-19
H_PLANCK = 6.62607015e-34
G0 = 2 * E_CHARGE**2 / H_PLANCK          # conductance quantum, ~7.748e-5 S
R0 = 1 / G0                              # ~12.9 kOhm


def volts_per_quantum(v_bias, r_f):
    """Amplifier output (V) for a conductance of one G0: V_out = G V R_f."""
    return v_bias * r_f * G0


@dataclass
class Electronics:
    """Measurement chain. Defaults are the values of the original experiment."""
    v_bias: float = 0.020        # V applied to the contact
    r_f: float = 100e3           # feedback resistor of the I/V converter (Ohm)
    r_series: float = 0.0        # extra series resistance (Ohm)
    white_noise: float = 0.010   # rms noise at the output (V), measured on plateaus
    osc_amplitude: float = 0.15  # amplitude of the amplifier oscillation (V)
    osc_freq: float = 280e3      # its frequency (Hz)
    osc_below: float = 0.5       # oscillation present when G < osc_below * G0

    @property
    def v_per_g0(self):
        return volts_per_quantum(self.v_bias, self.r_f)

    def measure(self, g, t, rng):
        """Conductance trace (in G0) -> amplifier output voltage (V)."""
        g_eff = g / (1 + g * self.r_series / R0)         # series resistance
        v = g_eff * self.v_per_g0
        v = v + rng.normal(0, self.white_noise, v.size)
        if self.osc_amplitude > 0:
            phase = rng.uniform(0, 2 * np.pi)
            osc = self.osc_amplitude * np.sin(2 * np.pi * self.osc_freq * t + phase)
            v = v + np.where(g < self.osc_below, osc, 0.0)
        return v

    def to_conductance(self, v):
        """What the analysis reports: V_out converted back to units of G0."""
        return v / self.v_per_g0


@dataclass
class Contact:
    """Statistics of a breaking contact (all times in seconds, levels in G0).

    The defaults were chosen so that the simulated histogram looks like the
    measured one; they are not measured values.
    """
    n_start: tuple = (6, 9)          # first plateau, drawn uniformly in this range
    mean_plateau: float = 15e-6      # mean plateau duration
    level_spread: float = 0.05       # rms spread of a plateau around n G0, per quantum:
                                     # plateaus at higher n are less sharply quantized
    spread_offset: float = 0.08      # rms spread that every plateau has
    max_jump: int = 2                # a step can drop 1..max_jump quanta at once
    mean_transition: float = 2e-6    # mean duration of the jump between plateaus
    window: float = 500e-6           # oscilloscope window
    dt: float = 0.25e-6              # sampling interval (2000 points / 500 us)
    break_start: tuple = (30e-6, 120e-6)  # time at which the first step happens

    def spread(self, n):
        return self.spread_offset + self.level_spread * n

    def trace(self, rng):
        t = np.arange(0, self.window, self.dt)
        g = np.zeros_like(t)
        n = int(rng.integers(self.n_start[0], self.n_start[1] + 1))
        level = max(n + rng.normal(0, self.spread(n)), 0.3)
        t_end = rng.uniform(*self.break_start)
        g[t < t_end] = level
        while n > 0 and t_end < self.window:
            n -= int(rng.integers(1, self.max_jump + 1))
            new = max(n + rng.normal(0, self.spread(n)), 0.3) if n > 0 else 0.0
            ramp = rng.exponential(self.mean_transition)
            plateau = rng.exponential(self.mean_plateau) if n > 0 else self.window
            m = (t >= t_end) & (t < t_end + ramp)
            g[m] = level + (new - level) * (t[m] - t_end) / ramp
            m = t >= t_end + ramp
            g[m & (t < t_end + ramp + plateau)] = new
            level, t_end = new, t_end + ramp + plateau
        return t, g


def simulate(n_traces, contact=None, electronics=None, seed=0):
    """Generate n_traces traces; returns time (s), true G (G0) and measured G (G0)."""
    contact = contact or Contact()
    electronics = electronics or Electronics()
    rng = np.random.default_rng(seed)
    true, meas = [], []
    for _ in range(n_traces):
        t, g = contact.trace(rng)
        true.append(g)
        meas.append(electronics.to_conductance(electronics.measure(g, t, rng)))
    return t, np.array(true), np.array(meas)


def histogram(g_measured, bins=np.arange(-2, 10, 0.05)):
    counts, edges = np.histogram(np.ravel(g_measured), bins=bins)
    return 0.5 * (edges[1:] + edges[:-1]), counts


def peak_contrast(centres, counts, level=1.0, half_width=0.25):
    """How well the peak at `level` G0 stands out: counts at the peak over the
    mean counts in the two valleys half a quantum away (1 = no peak)."""
    at = lambda x: counts[np.argmin(abs(centres - x))]
    peak = max(at(level + d) for d in np.linspace(-0.1, 0.1, 5))
    valley = 0.5 * (at(level - 0.5) + at(level + 0.5))
    return peak / max(valley, 1)


# ----------------------------------------------------------------------------
# Series-resistance correction used in the original report
# ----------------------------------------------------------------------------
def corrected(g, x):
    """G_c = (1/G - X)^-1, with G and the result in G0 and X in units of 1/G0."""
    g = np.asarray(g, float)
    return 1 / (1 / g - x)


def fit_x(peaks):
    """Least-squares X such that the corrected peaks are 1, 2, 3, ... G0.

    For G_c = (1/G - X)^-1 this has a closed form only approximately, so we
    minimise U(X) = sum (G_c(i) - i)^2 numerically on a fine grid.
    """
    peaks = np.sort(np.asarray(peaks, float))
    n = np.arange(1, len(peaks) + 1)
    xs = np.linspace(0, 0.999 / peaks.max(), 20000)
    u = [np.sum((corrected(peaks, x) - n) ** 2) for x in xs]
    return xs[int(np.argmin(u))]
