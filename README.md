# Conductance quantization in copper nanocontacts

[Versión en español](README.es.md)

When a metal wire is thinned down to just a few atoms, its electrical conductance stops changing smoothly. It moves in steps, each one the size of the conductance quantum $G_0 = 2e^2/h \approx 77.5\ \mathrm{\mu S}$ (a resistance of about 12.9 kΩ), because electrons can only cross the contact through a whole number of channels. It is one of the most direct ways to see quantum mechanics in an electrical measurement, and it usually requires cryogenic temperatures.

There is a trick to see it at room temperature: touch two copper wires and pull them apart many times per second. For a few microseconds before they separate, the contact between them is only a few atoms wide. In this lab project we built the setup to do that, including the low-noise amplifier needed to measure currents of a few microamperes, and recorded how the conductance drops as the contact breaks.

The experiment was part of *Laboratorio 4* (B.Sc. in Physics, Universidad de Buenos Aires) in December 2025, and I did it together with my lab partner Lucas Virzi; we shared every part of the work. In 2026 I came back to it and found two problems in our analysis: the histogram was missing a calibration factor, and the amplifier oscillated exactly in the range where the most important step should appear. I also simulated what it would have taken to see the steps clearly ([see below](#revisiting-the-project-in-2026)). In short: we did see the conductance drop in flat steps as the contact broke, but with the data we kept we can't confirm that those steps are exact multiples of $G_0$, and a small change to the amplifier would most likely have been enough to show it.

![Oscilloscope traces converted to units of G0](figures/traces_in_g0.png)

## Setup

![Block diagram of the setup](figures/setup_diagram_en.png)

One copper wire is fixed and the other is mounted on a mechanical wave driver, which a function generator moves at 15 Hz with an amplitude of 5 Vpp, so the wires touch and separate over and over. We found those values by trial and error: below 10 Hz the contacts lasted too long to see any steps, and above 20 Hz the vibration added too much noise. The oscilloscope is triggered by the same function generator, so that each sweep catches the moment the contact forms and breaks. We recorded 40 sweeps of 500 µs, with 2000 points each. Everything sits inside a Faraday cage.

![Circuit: voltage divider and current-to-voltage converter](figures/circuit_en.png)

A voltage divider powered by a 9 V battery applies $V = 20\ \mathrm{mV}$ across the contact. We used batteries because the lab power supplies added too much noise. The current through the contact, of a few microamperes, goes into a current-to-voltage converter built with an OP-07, a low-noise op-amp, and a feedback resistor $R_f = 100\ \mathrm{k\Omega}$, so $1\ \mathrm{\mu A}$ comes out as $0.1\ \mathrm{V}$. The 1 µF capacitors on the op-amp's supply inputs filter the noise of the batteries.

## From voltage to conductance

The current is $I = V_{out}/R_f$ and the conductance $G = I/V$, so in units of the quantum

$$\frac{G}{G_0} = \frac{V_{out}}{R_f\ V\ G_0}$$

With our values, one quantum gives $V_{out} = R_f\ V\ G_0 \approx 0.155\ \mathrm{V}$ at the oscilloscope.

## What the original report did

We built a histogram with every point of the 40 sweeps, where the plateaus of the traces show up as peaks, and fitted a Gaussian to each peak, finding them at 0.46, 0.84 and 1.13 in what we labelled as units of $G_0$. They were not one quantum apart, so we attributed the difference to a resistance in series with the contact and corrected it with $G_c = (G^{-1} - X)^{-1}$, fitting $X$ so that the peaks would land on 1, 2 and 3. That gave $X = 0.563/G_0$ and a corrected quantum of $0.93\ G_0$. The [original report](report/original_2025/informe_original_2025.pdf) is kept in the repository.

## Revisiting the project in 2026

The raw oscilloscope data were lost, so I digitized the histogram and the three example traces from the report figures ([`tools/digitize.py`](tools/digitize.py), output in [`data/digitized`](data/digitized)). As a check, the digitized histogram adds up to about 84,600 points, close to the 80,000 that 40 sweeps of 2000 points should give. The full analysis is in [`notebooks/analysis.ipynb`](notebooks/analysis.ipynb).

### The missing calibration factor

The histogram spans from −0.4 to 1.25, the same range as the oscilloscope voltage in volts, and its peaks sit at the voltages of the plateaus. It was built from $V_{out}$ directly, without dividing by $0.155\ \mathrm{V}$. With the factor applied, the plateaus of the three runs (blue, orange and green in the figure at the top) sit at 7.2–7.7 $G_0$ when the contact starts to break and at 3.3–4.1 $G_0$ later, and the histogram peaks move to about 3.3, 5.5 and 7.3 $G_0$:

![Histogram with the calibration applied](figures/histogram_in_g0.png)

These are not whole numbers, and the drops between plateaus are jumps of several quanta at once. It also explains the series resistance: $X = 0.563/G_0$ means 7.3 kΩ, while the divider's output resistance is 39 Ω. The fit was absorbing the scale error, not a real resistance. Our implementation of the fit reproduces $X$ and the corrected peaks of the report, but not the final value of $0.93\ G_0$.

### An oscillation hides the first step

![Signal after the contact opens, and its spectrum](figures/open_contact_oscillation.png)

While the wires touch, the noise is about 10 mV, less than a tenth of a quantum. As soon as the contact opens, a clean oscillation of about 280 kHz and ±0.15 V appears, which is ±1 $G_0$. The last step before the contact breaks, the one at $1\ G_0$, is exactly the size of that oscillation, so in these traces it cannot be seen.

This looks like the classic instability of a current-to-voltage converter. While the contact is closed, the 39 Ω of the divider at the input keep the amplifier stable. When it opens, only the input capacitance $C_{in}$ is left, and the circuit rings at roughly

$$f \approx \sqrt{\frac{GBW}{2\pi R_f C_{in}}}$$

where $GBW \approx 0.6\ \mathrm{MHz}$ is the gain-bandwidth product of the OP-07. An input capacitance of about 12 pF, a short cable plus the op-amp, is enough to give 280 kHz. A capacitor of about 6 pF in parallel with $R_f$ would most likely have removed it while keeping enough bandwidth for steps that last microseconds. Without the circuit at hand I can't confirm it.

### What it would have taken: a simulation

I wrote a model ([`src/conductance_model.py`](src/conductance_model.py), with [tests](tests/)) that breaks a contact in steps of whole quanta, passes the trace through the same electronics (bias, amplifier, noise and oscillation) and builds the histogram. The contact parameters were chosen so that the simulated traces look like the measured ones; they are not measurements.

![Measured and simulated traces](figures/simulated_vs_measured_traces.png)

With the electronics as we built them, the oscillation turns the open-contact peak into a band that reaches ±1 $G_0$, and its edge falls right on the $1\ G_0$ peak. Removing the oscillation uncovers it even at 20 mV, because the remaining noise is small. Raising the bias to 80 mV, the most the divider can give with a 9 V battery, also helps, since the oscillation stays the same in volts while a quantum grows to 0.62 V.

![Simulated histograms for four versions of the electronics](figures/simulated_histograms.png)

Once the oscillation is gone, the number of sweeps sets how precisely the $1\ G_0$ peak can be located: about ±0.05 $G_0$ with 40 sweeps and ±0.02 $G_0$ with 100–200, the number the report recommended.

![Uncertainty of the 1 G0 peak vs number of sweeps](figures/sweeps_needed.png)

So what can we say? We did see the conductance fall through flat plateaus over a few microseconds as the contact broke, which is what a contact a few atoms wide does. What the data that survive cannot show is that those plateaus are whole multiples of $G_0$. For that, the amplifier needed to be stable first; the number of sweeps came second. The [revised report](report/report_en.pdf) (also in [Spanish](report/informe.pdf)) includes these corrections.

## Limitations

- There are no raw data; everything comes from three example traces and a histogram digitized from the report.
- The explanation of the oscillation is an estimate based on typical values of the OP-07; the circuit is no longer available to check it.
- The contact model is deliberately simple (steps of one or two quanta, Gaussian spread of each plateau) and its parameters were tuned by eye.

## References

1. R. Landauer, *Spatial variation of currents and fields due to localized scatterers in metallic conduction*, IBM J. Res. Dev. **1**, 223 (1957).
2. P. García-Mochales and P. A. Serena, *Disorder as origin of residual resistance in nanowires*, Phys. Rev. Lett. **79**, 2316 (1997).
3. D. F. Holcomb, *Quantum electrical transport in samples of limited dimensions*, Am. J. Phys. **67**, 278 (1999).
4. J. L. Costa-Krämer, N. García and H. Olin, *Conductance quantization histograms of gold nanowires at 4 K*, Phys. Rev. B **55**, 12910 (1997).
5. E. L. Foley, D. Candela, K. M. Martini and M. T. Tuominen, *An undergraduate laboratory experiment on quantized conductance in nanocontacts*, Am. J. Phys. **67**, 389 (1999).
6. Analog Devices, *OP07 Ultralow Offset Voltage Operational Amplifier*, datasheet.

---

Santino Viviani · [LinkedIn](https://www.linkedin.com/in/santino-viviani-33233a379/)

Code under the MIT license; text, figures and data under CC BY 4.0.
