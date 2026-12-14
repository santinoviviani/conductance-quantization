"""Checks for src/conductance_model.py. Run with: python -m pytest"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from conductance_model import (G0, R0, Contact, Electronics, corrected, fit_x,  # noqa: E402
                               simulate, volts_per_quantum)


def test_conductance_quantum():
    assert G0 == pytest.approx(7.748091729e-5, rel=1e-9)
    assert R0 == pytest.approx(12906.4, rel=1e-4)


def test_calibration_of_the_experiment():
    # 20 mV across the contact and a 100 kOhm feedback resistor: 155 mV per quantum
    assert volts_per_quantum(0.020, 100e3) == pytest.approx(0.155, abs=1e-3)


def test_noiseless_chain_is_transparent():
    e = Electronics(white_noise=0, osc_amplitude=0)
    rng = np.random.default_rng(0)
    t, g = Contact().trace(rng)
    assert np.allclose(e.to_conductance(e.measure(g, t, rng)), g)


def test_traces_end_open_and_start_high():
    _, g, _ = simulate(50, seed=1)
    assert np.all(g[:, -1] == 0)
    assert np.all(g[:, 0] > 4)


def test_series_resistance_fit_recovers_known_value():
    x_true = 0.05                       # in units of 1/G0
    peaks = 1 / (1 / np.array([1.0, 2.0, 3.0]) + x_true)
    assert fit_x(peaks) == pytest.approx(x_true, abs=1e-3)
    assert np.allclose(corrected(peaks, fit_x(peaks)), [1, 2, 3], atol=0.01)


def test_reproduces_the_original_fit():
    # peaks of the original report (read from its fit figure)
    assert fit_x([0.51, 0.855, 1.13]) == pytest.approx(0.563, abs=0.005)
