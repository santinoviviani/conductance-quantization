"""Build notebooks/analysis.ipynb (run once, then execute it with jupyter nbconvert)."""
import nbformat as nbf

md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell

cells = [
md("""# Conductance quantization: re-analysis and simulation

Added in 2026; **not part of the original 2025 experiment**. The raw oscilloscope data were
lost, so everything here starts from the curves digitized from the report figures
(`tools/digitize.py`). The notebook

1. converts the measurements to units of $G_0 = 2e^2/h$ with the calibration described in the report,
2. looks at the noise, and at the oscillation that appears when the contact opens,
3. reproduces the original series-resistance fit,
4. uses a Monte Carlo model of breaking contacts (`src/conductance_model.py`) to ask which
   measurement conditions would have resolved the quantized steps."""),
code("""import sys
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit

ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT / "src"))
from conductance_model import (G0, R0, Electronics, Contact, simulate, histogram,
                               corrected, fit_x)

FIG, DATA = ROOT / "figures", ROOT / "data" / "digitized"
C = ["#257de0", "#f47230", "#00b894"]           # the three runs (validated palette)
C_TXT, C_MUTED = "#191919", "#666666"
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 150, "font.size": 11,
    "axes.edgecolor": C_MUTED, "xtick.color": C_MUTED, "ytick.color": C_MUTED,
    "axes.grid": True, "grid.color": "#e6e6e6", "axes.spines.top": False,
    "axes.spines.right": False, "lines.linewidth": 1.5, "legend.frameon": False})

load = lambda f, skip=2: np.loadtxt(DATA / f, delimiter=",", skiprows=skip)
traces = {n: load(f"oscilloscope_trace_{n}.csv") for n in "123"}
hist = load("histogram_original_axis.csv", skip=3)"""),
md("""## 1. Calibration

The report converts the amplifier output to conductance with $I = V_{out}/R_f$ and
$G = I/V$, using $R_f = 100\\ \\mathrm{k\\Omega}$ and $V = 20\\ \\mathrm{mV}$. In units of $G_0$:

$$\\frac{G}{G_0} = \\frac{V_{out}}{R_f\\ V\\ G_0}$$"""),
code("""el = Electronics()
print(f"G0 = {G0:.4e} S,  1/G0 = {R0/1e3:.2f} kOhm")
print(f"One quantum G0 gives V_out = {el.v_per_g0*1e3:.0f} mV")

def plateau(n, a, b):
    t, v = traces[n].T
    m = (t > a) & (t < b)
    return v[m].mean(), v[m].std()

print("\\nPlateaus of the three runs:")
for n, a, b in [("1", 1320, 1370), ("1", 1390, 1425), ("2", 1320, 1355),
                ("2", 1372, 1398), ("3", 1320, 1355), ("3", 1372, 1398)]:
    mu, s = plateau(n, a, b)
    print(f"  run {n}: {mu:.3f} V (rms {s*1e3:.0f} mV)  ->  {mu/el.v_per_g0:.2f} G0")"""),
md("""The histogram of the report, labelled in $G_0$, spans the same range as the oscilloscope
voltage in volts (−0.4 to 1.25), and its peaks sit at the plateau voltages. The conversion
factor of 0.155 V per $G_0$ was apparently not applied. Below, the traces and the histogram
are converted with it."""),
code("""fig, ax = plt.subplots(figsize=(9, 4.8))
for (n, d), col in zip(traces.items(), C):
    ax.plot(d[:, 0], d[:, 1] / el.v_per_g0, color=col, label=f"Run {n}")
ax.set_yticks(range(-3, 9))
ax.set_xlabel("Time (µs)"); ax.set_ylabel("Conductance ($G_0$)")
ax.set_title("Oscilloscope traces converted to units of $G_0$", loc="left")
ax.legend(loc="upper right")
fig.tight_layout(); fig.savefig(FIG / "traces_in_g0.png")

x_g0 = hist[:, 0] / el.v_per_g0
fig, ax = plt.subplots(figsize=(9, 4.5))
w = (hist[1, 0] - hist[0, 0]) / el.v_per_g0
ax.bar(x_g0, hist[:, 1], width=w * 0.92, color=C[0])
ax.set_xticks(range(-2, 10))
ax.set_xlabel("Conductance ($G_0$)"); ax.set_ylabel("Counts")
ax.set_title("Histogram of the 40 sweeps with the calibration applied", loc="left")
fig.tight_layout(); fig.savefig(FIG / "histogram_in_g0.png")
for lo, hi in [(2.4, 3.6), (4.8, 6.0), (6.6, 7.8)]:
    m = (x_g0 > lo) & (x_g0 < hi)
    print(f"peak between {lo} and {hi} G0 at {x_g0[m][np.argmax(hist[m, 1])]:.2f} G0")
print("total counts:", int(hist[:, 1].sum()), "(40 sweeps x 2000 points = 80000)")"""),
md("""**Reading.** With the calibration applied, the plateaus sit at about 7.2–7.7 $G_0$ (the
contact just before it starts breaking) and 3.3–4.1 $G_0$, and the histogram peaks at
about 3, 5.4 and 7.3 $G_0$. These are not integers, and the steps between plateaus are
jumps of several quanta at once. The region below ~1.5 $G_0$, where the clearest step
($1\\ G_0$) should appear, is covered by the peak of the open contact."""),
md("""## 2. Noise and the oscillation of the open contact"""),
code("""fig, ax = plt.subplots(1, 2, figsize=(12, 4), gridspec_kw=dict(width_ratios=[1.4, 1]))
for (n, d), col in zip(traces.items(), C):
    m = (d[:, 0] > 1450) & (d[:, 0] < 1500)
    ax[0].plot(d[m, 0], d[m, 1] / el.v_per_g0, color=col, label=f"Run {n}")
ax[0].axhspan(-1, 1, color=C_MUTED, alpha=0.08, lw=0)
ax[0].set_xlabel("Time (µs)"); ax[0].set_ylabel("Conductance ($G_0$)")
ax[0].set_title("Open contact: ±1 $G_0$ band shaded", loc="left")
ax[0].legend(loc="upper right", ncol=3)

for (n, d), col in zip(traces.items(), C):
    m = d[:, 0] > 1450
    tt = np.arange(1450, d[m, 0].max(), 0.25)
    vv = np.interp(tt, d[m, 0], d[m, 1]); vv -= vv.mean()
    f = np.fft.rfftfreq(tt.size, 0.25e-6) / 1e3
    p = np.abs(np.fft.rfft(vv * np.hanning(tt.size)))
    ax[1].plot(f, p / p.max(), color=col)
    print(f"run {n}: rms {d[m,1].std()*1e3:.0f} mV = {d[m,1].std()/el.v_per_g0:.2f} G0, "
          f"main frequency {f[np.argmax(p)]:.0f} kHz")
ax[1].set_xlim(0, 1000); ax[1].set_xlabel("Frequency (kHz)"); ax[1].set_ylabel("Relative amplitude")
ax[1].set_title("Spectrum of the open-contact signal", loc="left")
fig.tight_layout(); fig.savefig(FIG / "open_contact_oscillation.png")

for n, a, b in [("1", 1320, 1370), ("2", 1320, 1355), ("3", 1320, 1355)]:
    print(f"run {n}, closed contact: rms {plateau(n, a, b)[1]*1e3:.0f} mV")"""),
md("""**Reading.** While the wires touch, the noise is about 10 mV rms, less than a tenth of
a quantum. As soon as the contact opens, a clean oscillation of about 280 kHz and
±0.15 V (±1 $G_0$) appears. That is the behaviour of a transimpedance amplifier that
becomes unstable when its input is left open: with the contact closed, the 39 Ω of the
divider at the input keeps the loop stable; with it open, only the input capacitance
$C_{in}$ is left. A standard estimate puts the ringing at

$$f \\approx \\sqrt{\\frac{GBW}{2\\pi R_f C_{in}}}$$

where $GBW$ is the gain-bandwidth product of the op-amp."""),
code("""GBW = 0.6e6          # typical gain-bandwidth product of the OP-07 (datasheet)
Rf, f_obs = 100e3, 280e3
C_in = GBW / (2 * np.pi * Rf * f_obs**2)
C_f = np.sqrt(C_in / (2 * np.pi * Rf * GBW))
print(f"Input capacitance that gives {f_obs/1e3:.0f} kHz: C_in ~ {C_in*1e12:.0f} pF")
print(f"Feedback capacitor for ~45 deg phase margin: C_f ~ {C_f*1e12:.0f} pF "
      f"(bandwidth 1/(2 pi Rf Cf) ~ {1/(2*np.pi*Rf*C_f)/1e3:.0f} kHz)")"""),
md("""A input capacitance of about 12 pF (a short cable plus the op-amp) is enough to explain
the frequency we see. A capacitor of a few pF in parallel with $R_f$ would most likely have
removed the oscillation while keeping a bandwidth of a few hundred kHz, enough for steps
that last microseconds. This is an estimate: without the circuit at hand it cannot be
checked."""),
md("""## 3. The original series-resistance fit

The report fits the parameter $X$ in $G_c = (G^{-1} - X)^{-1}$ so that the first three
peaks become 1, 2 and 3 $G_0$."""),
code("""for label, peaks in [("peaks read from the fit figure", [0.51, 0.855, 1.13]),
                    ("peaks quoted in the text      ", [0.460, 0.8395, 1.1276])]:
    X = fit_x(peaks)
    print(f"{label}: X = {X:.3f} / G0  ->  corrected peaks {np.round(corrected(peaks, X), 2)}")
print(f"\\nX = 0.563 / G0 corresponds to {0.563 * R0 / 1e3:.1f} kOhm in series "
      f"(the divider output is 39 Ohm)")"""),
md("""Our implementation reproduces the report: $X \\approx 0.56$ and corrected peaks at 0.72,
1.65 and 3.11, from the peak values of the fit figure (the values quoted in the text give
slightly different numbers). The corrected peaks are not near 1, 2 and 3, and a series
resistance of 7 kΩ has no place in the circuit. Both are symptoms of the missing
calibration factor: the fit was absorbing a scale error, not a resistance. We could not
reproduce the final value $G_c = 0.93\\ G_0$."""),
md("""## 4. Monte Carlo: what would it have taken to see the steps?

The model breaks a contact in steps of whole quanta (with a spread that mimics partial
transmission), passes the trace through the electronics of the experiment and builds
the histogram. Its contact parameters were chosen so that the synthetic traces look like
the measured ones; they are not measurements."""),
code("""t, g_true, g_meas = simulate(3, seed=4)
fig, ax = plt.subplots(1, 2, figsize=(12, 4), sharey=True)
for (n, d), col in zip(traces.items(), C):
    ax[0].plot(d[:, 0] - 1300, d[:, 1] / el.v_per_g0, color=col)
ax[0].set_title("Measured (digitized)", loc="left"); ax[0].set_xlim(0, 270)
for k, col in enumerate(C):
    ax[1].plot(t * 1e6, g_meas[k], color=col)
ax[1].set_title("Simulated, same electronics", loc="left"); ax[1].set_xlim(0, 270)
for a in ax:
    a.set_xlabel("Time (µs)"); a.set_yticks(range(-2, 10))
ax[0].set_ylabel("Conductance ($G_0$)")
fig.tight_layout(); fig.savefig(FIG / "simulated_vs_measured_traces.png")"""),
code("""scenarios = {
    "As built: 20 mV, amplifier oscillates": Electronics(),
    "20 mV, oscillation removed": Electronics(osc_amplitude=0),
    "80 mV, amplifier oscillates": Electronics(v_bias=0.08),
    "80 mV, oscillation removed": Electronics(v_bias=0.08, osc_amplitude=0),
}
N = 400
bins = np.arange(-2, 10, 0.05)
_, g_true, _ = simulate(N, seed=7)
c_true, h_true = histogram(g_true, bins)
top = 1.6 * h_true[(c_true > 0.5) & (c_true < 6)].max()
fig, axs = plt.subplots(2, 2, figsize=(12, 7), sharex=True)
for ax, (name, e) in zip(axs.flat, scenarios.items()):
    _, _, gm = simulate(N, electronics=e, seed=7)
    c, h = histogram(gm, bins)
    ax.fill_between(c, h, step="mid", color=C[0], alpha=0.85, lw=0, label="Measured histogram")
    ax.step(c, h_true, where="mid", color=C_TXT, lw=0.8, label="True conductance")
    ax.set_ylim(0, top); ax.set_xlim(-1.5, 6)
    ax.set_xticks(range(-1, 7)); ax.set_title(name, loc="left", fontsize=10)
    ax.text(0.45, top * 0.95, "open-contact peak\\ngoes off scale", ha="left", va="top", fontsize=8, color=C_MUTED)
for ax in axs[1]: ax.set_xlabel("Conductance ($G_0$)")
for ax in axs[:, 0]: ax.set_ylabel("Counts")
axs[0, 0].legend(loc="upper right", fontsize=9)
fig.suptitle(f"Simulated histograms, {N} sweeps each", x=0.01, ha="left")
fig.tight_layout(); fig.savefig(FIG / "simulated_histograms.png")"""),
md("""**Reading.** The black line is the true conductance, with peaks at 1, 2, 3 and 4 $G_0$.
In the "as built" case the oscillation of the open contact turns the zero peak into a
broad band that reaches ±1 $G_0$. The edge of that band falls right on 1 $G_0$, so a peak
there cannot be told apart from the oscillation; the peaks from 2 $G_0$ up survive. Removing the oscillation
is what matters: once it is gone, the histogram follows the true conductance closely even at
20 mV, because the remaining noise (10 mV, about 0.06 $G_0$) is small. Raising the bias to
80 mV, the most the divider can give with a 9 V battery, shrinks the oscillation to about
0.25 $G_0$ (it is fixed in volts, and a quantum is now 0.62 V), which already uncovers the
1 $G_0$ peak."""),
md("""### How many sweeps?

With the oscillation removed, we estimate the position of the $1\\ G_0$ peak with a
Gaussian fit, repeating the simulation 30 times for each number of sweeps."""),
code("""gauss = lambda x, a, mu, s: a * np.exp(-0.5 * ((x - mu) / s) ** 2)
e = Electronics(osc_amplitude=0)
Ns = [10, 20, 40, 100, 200, 400, 1000]
spread = []
for n_sw in Ns:
    mus = []
    for rep in range(30):
        _, _, gm = simulate(n_sw, electronics=e, seed=1000 + rep)
        c, h = histogram(gm, np.arange(0.3, 1.7, 0.05))
        try:
            p, _ = curve_fit(gauss, c, h, p0=[h.max(), 1.0, 0.3], maxfev=5000,
                                 bounds=([0, 0.6, 0.05], [np.inf, 1.4, 0.8]))
            mus.append(p[1])
        except RuntimeError:
            pass
    spread.append(np.std(mus))
    print(f"{n_sw:4d} sweeps: 1 G0 peak at {np.mean(mus):.3f} +- {np.std(mus):.3f} G0 "
          f"({len(mus)}/30 fits converged)")

fig, ax = plt.subplots(figsize=(7, 4))
ax.loglog(Ns, spread, "o-", color=C[0], ms=7)
ax.set_xlabel("Number of sweeps"); ax.set_ylabel("Scatter of the 1 $G_0$ peak ($G_0$)")
ax.set_title("Uncertainty of the 1 $G_0$ peak vs. number of sweeps", loc="left")
fig.tight_layout(); fig.savefig(FIG / "sweeps_needed.png")"""),
md("""**Reading.** The scatter of the peak position falls roughly as $1/\\sqrt{N}$. With 40
sweeps it is about ±0.05 $G_0$; 100–200 sweeps, the number the report recommended, bring it
to ±0.02–0.03 $G_0$. So the number of sweeps was not the main limitation:
the amplifier oscillation and the missing calibration factor were."""),
md("""## Summary

| | Original report | This re-analysis |
|---|---|---|
| Scale of the histogram | labelled in $G_0$ | in volts; 1 $G_0$ = 0.155 V |
| Plateaus | peaks at 0.46, 0.84, 1.13 "$G_0$" | 3.3–4.1 and 7.2–7.7 $G_0$, not integers |
| Series resistance | $X = 0.563/G_0$ (7.3 kΩ) | absorbs the scale error; no 7 kΩ in the circuit |
| 1 $G_0$ step | not discussed | hidden by a 280 kHz amplifier oscillation (±1 $G_0$) |
| What would fix it | more sweeps (100–200) | stabilise the amplifier (a few pF across $R_f$); then 40 sweeps suffice |"""),
]

nb = nbf.v4.new_notebook()
nb["cells"] = cells
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, "notebooks/analysis.ipynb")
print("notebook written")
