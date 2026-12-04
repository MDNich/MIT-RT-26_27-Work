"""Conditional Iris booster recovery: vector drag, ISA density, prescribed winds.

Recovery force model reused from the verified 3 December study. The new study
initializes it with native launch-relative apogee positions and velocities.
"""
from pathlib import Path
import csv
import hashlib
import json
import math
import platform
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FT = 0.3048
MPH = 0.44704
H = 16000 * FT
ELEV = 268.603118896
LAT = 42.70416776971639
LON = -77.19029501648315
DELAY = 0.0
MAIN_H = 1500 * FT
SEED = 20261203
N = 2000
DT = 0.05


def density(h):
    """ISA troposphere, matching the constants in OpenRocket ExtendedISAModel."""
    t = 288.15 - 0.0065 * (np.asarray(h) + ELEV)
    p = 101325.0 * (t / 288.15) ** (9.80665 / (287.053 * 0.0065))
    return p / (287.053 * t)


def gravity(h):
    sin2 = np.sin(np.radians(LAT)) ** 2
    g0 = 9.7803267714 * (1 + 0.00193185138639 * sin2) / np.sqrt(1 - 0.00669437999013 * sin2)
    return g0 * (6371000 / (6371000 + ELEV + np.asarray(h))) ** 2


def wind(h, p):
    """p columns: surface speed, meteorological FROM bearing, aloft gain, turn.

    A fixed vertical wind realization per flight. All bearings are in radians;
    positive turn is clockwise. No turbulence or vertical wind is imposed.
    """
    f = np.clip((h - 10) / (H - 10), 0, 1)
    speed = p[:, 0] * (1 + (p[:, 2] - 1) * f)
    angle = p[:, 1] + p[:, 3] * f
    return np.column_stack((-speed * np.sin(angle), -speed * np.cos(angle), np.zeros(len(h))))


def derivative(y, p, area_mass, const_rho=None):
    relative = y[:, 3:] - wind(y[:, 2], p)
    rho = density(y[:, 2]) if const_rho is None else const_rho
    g = gravity(y[:, 2]) if const_rho is None else gravity(0)
    acc = -0.5 * np.asarray(rho) * area_mass * np.linalg.norm(relative, axis=1)
    accel = relative * np.asarray(acc)[:, None]
    accel[:, 2] -= g
    return np.column_stack((y[:, 3:], accel))


def segment(y, t, stop_h, p, area_mass, dt=DT, trace=False, const_rho=None):
    """RK4, with linear interpolation to each trajectory's altitude event."""
    y = np.array(y, dtype=float, copy=True)
    t = np.array(t, dtype=float, copy=True)
    stop_h = np.broadcast_to(stop_h, len(y))
    area_mass = np.broadcast_to(area_mass, len(y))
    saved = [np.r_[t[0], y[0]]] if trace else []
    for _ in range(int(1500 / dt)):
        ix = np.flatnonzero(y[:, 2] > stop_h + 1e-9)
        if len(ix) == 0:
            return y, t, np.array(saved)
        a, q, c = y[ix], p[ix], area_mass[ix]
        k1 = derivative(a, q, c, const_rho)
        k2 = derivative(a + dt / 2 * k1, q, c, const_rho)
        k3 = derivative(a + dt / 2 * k2, q, c, const_rho)
        k4 = derivative(a + dt * k3, q, c, const_rho)
        b = a + dt / 6 * (k1 + 2*k2 + 2*k3 + k4)
        hit = b[:, 2] <= stop_h[ix]
        fraction = np.ones(len(ix))
        fraction[hit] = (a[hit, 2] - stop_h[ix][hit]) / (a[hit, 2] - b[hit, 2])
        y[ix] = a + (b - a) * fraction[:, None]
        t[ix] += dt * fraction
        y[ix[hit], 2] = stop_h[ix[hit]]
        if trace:
            saved.append(np.r_[t[0], y[0]])
        if not np.isfinite(y).all():
            raise RuntimeError("Nonfinite integration result")
    raise RuntimeError("Recovery did not complete")
