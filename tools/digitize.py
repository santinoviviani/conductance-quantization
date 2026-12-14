"""Digitize the figures of the original report.

The raw oscilloscope data of this experiment were not preserved, so the
histogram and the three example traces were extracted from the report
figures. Axis calibration uses the pixel positions of the grid lines
(detected automatically, values hard-coded below).

Note: the histogram axis is labelled "G (2e^2/h)" in the report, but its
values coincide with the oscilloscope voltage in volts (see README). Here the
digitized histogram is stored as it appears, in the units of the figure.

Usage:
    python tools/digitize.py <figures folder> <output folder>
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def load(path):
    return np.asarray(Image.open(path).convert("RGB")).astype(int)


def lin(p, p0, p1, v0, v1):
    return v0 + (np.asarray(p, float) - p0) * (v1 - v0) / (p1 - p0)


# ----------------------------------------------------------------------------
def digitize_histogram(src):
    """histogram_original.png -> bin centres, bin width and counts.

    x: -0.25 -> col 171, 1.25 -> col 786 ; y: 0 -> row 471, 5000 -> row 18
    """
    img = load(src)
    row = img[468]
    dark = [x for x in range(75, 849) if row[x].sum() < 200]
    edges = []
    for x in dark:
        if edges and x - edges[-1][-1] <= 1:
            edges[-1].append(x)
        else:
            edges.append([x])
    edges = np.array([np.mean(e) for e in edges])
    green = (img[..., 1] > img[..., 0] + 40) & (img[..., 1] > img[..., 2] + 40)
    centres, counts = [], []
    for e0, e1 in zip(edges[:-1], edges[1:]):
        c = int(round((e0 + e1) / 2))
        col = green[10:471, c - 2:c + 3].any(axis=1)
        rows = np.nonzero(col)[0]
        top = rows[0] + 10 - 1 if rows.size else 471   # black top border sits 1 px above
        centres.append(c)
        counts.append(max(0.0, lin(top, 471, 18, 0, 5000)))
    x = lin(centres, 171, 786, -0.25, 1.25)
    width = float(np.median(np.diff(x)))
    return np.column_stack([x, np.round(counts)]), width


# ----------------------------------------------------------------------------
TRACE_COLOURS = {          # matplotlib tab colours drawn with alpha 0.7 on white
    "1": (99, 160, 203),   # blue
    "2": (255, 166, 87),   # orange
    "3": (107, 188, 107),  # green
}


def digitize_traces(src):
    """oscilloscope_traces.png -> V(t) for each of the three runs.

    x: 1350 us -> col 233, 1550 us -> col 910 ; y: 1.2 V -> row 33, -0.4 V -> row 455
    """
    img = load(src)
    out = {}
    for name, rgb in TRACE_COLOURS.items():
        d = np.sqrt(((img - np.array(rgb)) ** 2).sum(axis=2))
        mask = d < 45
        mask[12:110, 900:1002] = False                    # legend box
        cols, rows = [], []
        for c in range(75, 1002):
            r = np.nonzero(mask[11:471, c])[0]
            if r.size:
                cols.append(c)
                rows.append(np.median(r) + 11)
        t = lin(cols, 233, 910, 1350, 1550)
        v = lin(rows, 33, 455, 1.2, -0.4)
        out[name] = np.column_stack([t, v])
    return out


def main(src_dir, out_dir):
    src_dir, out_dir = Path(src_dir), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    note = "# Digitized from a figure of the original report (raw data not available).\n"

    hist, width = digitize_histogram(src_dir / "histogram_original.png")
    np.savetxt(out_dir / "histogram_original_axis.csv", hist, delimiter=",", fmt="%.4f",
               header=note + f"# bin width {width:.4f} in the figure's x units\n"
                      "x_figure_units,counts", comments="")

    for name, arr in digitize_traces(src_dir / "oscilloscope_traces.png").items():
        np.savetxt(out_dir / f"oscilloscope_trace_{name}.csv", arr, delimiter=",", fmt="%.4f",
                   header=note + "time_us,voltage_V", comments="")
    print("written to", out_dir)


if __name__ == "__main__":
    main(*sys.argv[1:3])
