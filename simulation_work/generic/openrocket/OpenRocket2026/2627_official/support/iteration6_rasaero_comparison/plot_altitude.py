"""Plot the saved OpenRocket Ensemble and the matching RASAero flight export.

Run with Python 3, NumPy, SciPy, Matplotlib and the LaTeX opensans package.
Pass the ORK and CSV paths as arguments to override the defaults.
"""
import argparse
import csv
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter
import numpy as np
from scipy.stats import t as student_t

HERE = Path(__file__).resolve().parent
DEFAULT_ORK = HERE.parents[1] / "20267.twostager.iteration6.ork"
DEFAULT_CSV = Path.home() / "Library/Mobile Documents/com~apple~CloudDocs/FlightTest_RAS.CSV"
FEET_PER_METRE = 1 / 0.3048


def opening_tag(line):
    return ET.fromstring(line.rstrip()[:-1] + b"/>")


def read_ensemble(path):
    """Read the altitude histories and the mean flight's staging events."""
    selected = False
    await_name = False
    recording = False
    expected = None
    series = {}
    events = []
    key = "mean"
    with zipfile.ZipFile(path) as archive, archive.open("rocket.ork") as xml:
        for raw in xml:
            line = raw.lstrip()
            if line.startswith(b"<datapoint>"):
                if recording:
                    time, height, _ = line[11:].split(b",", 2)
                    samples.append((float(time), float(height)))
                continue
            if line.startswith(b"<simulation "):
                await_name = True
            elif await_name and line.startswith(b"<name>"):
                selected = ET.fromstring(line).text.strip().casefold() == "ensemble"
                await_name = False
            elif selected:
                if line.startswith(b"<ensembledata "):
                    expected = int(opening_tag(line).attrib["runs"])
                    key = "sd"
                elif line.startswith(b"<ensemblerun "):
                    key = int(opening_tag(line).attrib["number"])
                elif line.startswith(b"<databranch "):
                    branch = opening_tag(line)
                    recording = branch.attrib["name"] == "Sustainer"
                    if recording:
                        if branch.attrib["types"].split(",")[:2] != ["Time", "Altitude"]:
                            raise ValueError("Unexpected OpenRocket time and altitude columns")
                        samples = []
                elif recording and key == "mean" and line.startswith(b"<event "):
                    event = ET.fromstring(line)
                    kind = event.attrib["type"]
                    if kind in ("burnout", "stageseparation"):
                        events.append((kind, float(event.attrib["time"])))
                elif line.startswith(b"</databranch>") and recording:
                    if key in series or not samples:
                        raise ValueError(f"Missing or duplicate sustainer history for {key}")
                    series[key] = np.asarray(samples)
                    recording = False
                elif line.startswith(b"</simulation>"):
                    break

    if not expected or set(series) != {"mean", "sd", *range(1, expected + 1)}:
        raise ValueError("Expected an Ensemble simulation with all member trajectories")
    if [kind for kind, _ in events] != ["burnout", "stageseparation", "burnout"]:
        raise ValueError("Expected the two-stage Ensemble event sequence")
    time, mean = series["mean"].T
    sd_time, sd = series["sd"].T
    np.testing.assert_array_equal(time, sd_time)
    if np.any(np.diff(time) <= 0) or not np.isfinite([time, mean, sd]).all():
        raise ValueError("Incomplete or unordered OpenRocket results")
    # Match OpenRocket's common time grid and stop at the last shared sample.
    aligned = []
    for member in range(1, expected + 1):
        seconds, altitude = series[member].T
        if np.any(np.diff(seconds) < 0) or seconds[0] > time[0] or seconds[-1] < time[-1]:
            raise ValueError(f"Invalid time coverage for member {member}")
        aligned.append(np.interp(time, seconds, altitude))
    aligned = np.asarray(aligned)
    np.testing.assert_allclose(np.mean(aligned, axis=0), mean, atol=1e-7, rtol=1e-9)
    np.testing.assert_allclose(np.std(aligned, axis=0, ddof=1), sd, atol=1e-7, rtol=1e-9)
    ci = student_t.ppf(0.975, expected - 1) * sd / np.sqrt(expected)
    low, high = np.percentile(aligned, (2.5, 97.5), axis=0)
    event_times = [seconds for _, seconds in events]
    return (time, mean * FEET_PER_METRE, ci * FEET_PER_METRE,
            low * FEET_PER_METRE, high * FEET_PER_METRE, expected, event_times)


def read_rasaero(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = csv.DictReader(handle)
        samples = [(float(row["Time (sec)"]), float(row["Altitude (ft)"])) for row in rows]
    time, altitude = np.asarray(samples).T
    if np.any(np.diff(time) < 0) or not np.isfinite(samples).all():
        raise ValueError("Incomplete or unordered RASAero results")
    return time, altitude


def plot(ensemble, rasaero, output):
    time, mean, ci, low, high, count, event_times = ensemble
    ras_time, ras_height = rasaero
    ink, secondary, grid = "#162E41", "#445D70", "#D9E3EA"
    blue, inner, outer, orange = "#005179", "#74B9D9", "#D7EDF6", "#C34A15"
    mpl.rcParams.update({
        "text.usetex": True,
        "font.family": "sans-serif",
        "text.latex.preamble": r"\usepackage[T1]{fontenc}\usepackage[defaultsans]{opensans}",
        "font.size": 12,
        "text.color": ink,
        "axes.labelcolor": ink,
        "xtick.color": secondary,
        "ytick.color": secondary,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#92A7B5",
        "axes.linewidth": 0.8,
        "axes.axisbelow": True,
        "axes.labelsize": 13,
        "axes.labelpad": 8,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "xtick.major.pad": 7,
        "ytick.major.pad": 7,
        "path.simplify_threshold": 0.04,
    })
    fig = plt.figure(figsize=(40/3, 7.5), facecolor="white")
    full = fig.add_axes([0.103, 0.194, 0.460, 0.545])
    zoom = fig.add_axes([0.663, 0.194, 0.308, 0.545])
    fig.text(0.036, 0.921, r"\textbf{Altitude vs.\ time}", fontsize=25, va="center")
    #fig.text(0.971, 0.918, rf"Iteration 6 \enspace\textperiodcentered\enspace {count} OpenRocket flights",
    #         fontsize=13, ha="right", va="center", color=secondary)
    dash = (0, (4.3, 2.2))
    for ax, heading in [(full, "First 90 seconds"), (zoom, "Near apogee")]:
        ax.set_title(r"\textbf{" + heading + "}", loc="left", fontsize=15, pad=12, color=ink)
        ax.grid(axis="y", color=grid, lw=0.75)
        ax.grid(axis="x", color="#EDF2F5", lw=0.55)
        ax.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"{y:,.0f}"))
        ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:,.0f}"))
        ax.set_xlabel("Time since launch (s)")
        ax.fill_between(time, low, high, facecolor=outer, edgecolor="none")
        ax.fill_between(time, mean - ci, mean + ci, facecolor=inner, edgecolor="none")
        ax.plot(time, mean, color=blue, lw=2.2, solid_capstyle="round")
        ax.plot(ras_time, ras_height, color=orange, lw=2.1, ls=dash, dash_capstyle="round")
    full.set_ylabel("Altitude above launch site (ft)")
    full.set(xlim=(0, 90), ylim=(0, 80000), xticks=np.arange(0, 91, 10),
             yticks=np.arange(0, 80001, 10000))
    # Stagger the label heights so the closely spaced lines stay distinguishable.
    markers = [("Booster burnout", 76600), ("Stage separation", 71900),
               ("Sustainer burnout", 67200)]
    for seconds, (label, height) in zip(event_times, markers):
        full.plot([seconds, seconds, 15.4], [0, height, height],
                  color=secondary, lw=0.65, zorder=1.8)
        full.text(16.3, height, label, va="center", fontsize=10.5, color=ink)
        full.text(43, height, f"{seconds:.2f} s", ha="right", va="center",
                  fontsize=10.5, color=secondary)
    zoom.set(xlim=(40, 90), ylim=(56000, 76000), xticks=np.arange(40, 91, 10),
             yticks=np.arange(56000, 76001, 4000))
    for seconds, altitude, color, dy in [(ras_time, ras_height, orange, 19), (time, mean, blue, -26)]:
        peak = np.argmax(altitude)
        x, y = seconds[peak], altitude[peak]
        zoom.plot(x, y, "o", ms=7, mec="white", mew=1.2, color=color, zorder=5)
        zoom.annotate(r"\textbf{" + f"{y:,.0f} ft" + "}", (x, y), xytext=(0, dy),
                      textcoords="offset points", ha="center", va="center",
                      color=color, fontsize=12.5, zorder=6)

    handles = [
        Line2D([], [], color=blue, lw=2.5, label="OpenRocket mean"),
        Patch(facecolor=inner, label=r"95\% confidence interval for the mean"),
        Patch(facecolor=outer, label=r"2.5th--97.5th percentiles"),
        Line2D([], [], color=orange, lw=2.1, ls=dash, dash_capstyle="round", label="RASAero II"),
    ]
    fig.legend(handles=handles, loc="center", bbox_to_anchor=(0.036, 0.847, 0.935, 0),
               ncol=4, frameon=False, fontsize=12.5, handlelength=2.0, handletextpad=0.6,
               mode="expand", borderaxespad=0, borderpad=0)
    fig.add_artist(Line2D([0.036, 0.971], [0.085, 0.085], transform=fig.transFigure,
                          lw=0.8, color=grid))
    #fig.text(0.036, 0.046,
    #         rf"OpenRocket statistics end at {time[-1]:.1f} s, the last sample shared by all {count} flights. "
    #         rf"RASAero II continues to {ras_time[-1]:,.1f} s.",
    #         fontsize=11, va="center", color=secondary)
    fig.savefig(output.with_suffix(".pdf"), metadata={"Title": "Iteration 6 | Altitude vs. time"})
    fig.savefig(output.with_suffix(".png"), dpi=288)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ork", type=Path, nargs="?", default=DEFAULT_ORK)
    parser.add_argument("ras", type=Path, nargs="?", default=DEFAULT_CSV)
    args = parser.parse_args()
    plot(read_ensemble(args.ork), read_rasaero(args.ras), HERE / "iteration6-altitude")
