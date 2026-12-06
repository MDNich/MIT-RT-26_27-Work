"""Recovery continuation from native OR deployment states; vector drag + ISA.

No ascent approximation: position, velocity, mass and first deployed CdA come
from the native branch. The sustainer retains its drogue when the main opens.
"""
from pathlib import Path
import argparse
import json
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = json.loads((ROOT/'inputs/flight-settings.json').read_text())
ELEV = SETTINGS['launchaltitude']
LAT = SETTINGS['launchlatitude']
assert SETTINGS['geodeticmethod'] == 'spherical'
MAIN_HEIGHT = 457.2
MAIN_CDA = 1.6 * np.pi * (2.511552 / 2)**2
ATM = np.genfromtxt(ROOT/'inputs/native-atmosphere.csv', delimiter=',', names=True)


def derivative(y, p, cda_mass):
    h = y[:, 2]
    msl = h + ELEV
    assert np.all((msl >= 0) & (msl <= ATM['altitude_msl_m'][-1]))
    temperature = np.interp(msl, ATM['altitude_msl_m'], ATM['temperature_k'])
    pressure = np.interp(msl, ATM['altitude_msl_m'], ATM['pressure_pa'])
    rho = pressure / (287.053 * temperature)
    # Match OpenRocket SPHERICAL.addCoordinate(launch, local displacement).
    distance = np.hypot(y[:, 0], y[:, 1])
    bearing = np.arctan2(y[:, 0], y[:, 1])
    lat0 = np.radians(LAT)
    latitude = np.arcsin(np.sin(lat0)*np.cos(distance/6371000) +
                         np.cos(lat0)*np.sin(distance/6371000)*np.cos(bearing))
    sin2 = np.sin(latitude)**2
    g0 = 9.7803267714 * (1 + .00193185138639*sin2) / np.sqrt(1 - .00669437999013*sin2)
    g = g0 * (6371000 / (6371000 + msl))**2
    f = np.clip((h - 10) / (4876.8 - 10), 0, 1)
    speed = p[:, 0] * (1 + (p[:, 2] - 1) * f)
    angle = p[:, 1] + p[:, 3] * f
    relative = y[:, 3:].copy()
    relative[:, 0] += speed * np.sin(angle)
    relative[:, 1] += speed * np.cos(angle)
    acc = -.5 * rho * cda_mass * np.linalg.norm(relative, axis=1)
    acceleration = relative * acc[:, None]
    acceleration[:, 2] -= g
    # Reproduce the native recovery stepper's Coriolis convention exactly.
    omega2 = 2*7.2921150e-5
    ve, vn, vu = -y[:, 3], y[:, 4], y[:, 5]
    acceleration[:, 0] += omega2*(vn*np.sin(latitude)-vu*np.cos(latitude))
    acceleration[:, 1] += omega2*(-ve*np.sin(latitude))
    acceleration[:, 2] += omega2*ve*np.cos(latitude)
    return np.column_stack((y[:, 3:], acceleration))


def segment(y, t, stop_h, p, cda_mass, dt):
    y, t = y.copy(), t.copy()
    for _ in range(int(1800/dt)):
        ix = np.flatnonzero(y[:, 2] > stop_h + 1e-9)
        if not len(ix):
            return y, t
        a, q, c = y[ix], p[ix], cda_mass[ix]
        k1 = derivative(a, q, c)
        k2 = derivative(a + dt/2*k1, q, c)
        k3 = derivative(a + dt/2*k2, q, c)
        k4 = derivative(a + dt*k3, q, c)
        b = a + dt/6*(k1 + 2*k2 + 2*k3 + k4)
        hit = b[:, 2] <= stop_h
        frac = np.ones(len(ix))
        frac[hit] = (a[hit, 2] - stop_h)/(a[hit, 2] - b[hit, 2])
        y[ix] = a + frac[:, None]*(b-a)
        t[ix] += dt*frac
        y[ix[hit], 2] = stop_h
        if not np.isfinite(y).all():
            raise RuntimeError('Nonfinite recovery trajectory')
    raise RuntimeError('Recovery did not reach its altitude event')


def recover(rows, dt=.05):
    result = []
    for stage in ['Booster', 'Sustainer']:
        group = [r for r in rows if r['stage'] == stage]
        assert all(r['outcome'] == 'handoff' for r in group), 'Do not discard failed native ascents'
        assert all(not any(e['type'] == 'SIM_ABORT' for e in r['events']) for r in group)
        h = [r['handoff'] for r in group]
        y = np.array([[v[k] for k in ['east_m','north_m','height_m','vx_mps','vy_mps','vz_mps']] for v in h])
        t = np.array([v['time_s'] for v in h])
        mass = np.array([v['mass_kg'] for v in h])
        cda = np.array([v['initial_cda_m2'] for v in h])
        p = np.array([[r[k] for k in ['wind10_mps','wind_from_rad','aloft_gain','turn_rad']] for r in group])
        if stage == 'Sustainer':
            assert np.all(y[:,2] > MAIN_HEIGHT)
            y, t = segment(y, t, MAIN_HEIGHT, p, cda/mass, dt)
            main_time = t.copy()
            cda += MAIN_CDA
        y, t = segment(y, t, 0., p, cda/mass, dt)
        for i, r in enumerate(group):
            out = dict(r)
            out['outcome'] = 'complete'
            out['native_events'] = out.pop('events')
            out['recovery_events'] = []
            if stage == 'Sustainer':
                out['deployments'] = r['deployments'] + ['Sus Main Parachute']
                out['recovery_events'].append({'type':'RECOVERY_DEVICE_DEPLOYMENT', 'source':'Sus Main Parachute',
                                               'time_s':float(main_time[i]), 'height_m':MAIN_HEIGHT})
            out['recovery_events'].append({'type':'GROUND_HIT','time_s':float(t[i]),'height_m':0.})
            out.update(landing_time_s=float(t[i]), landing_east_m=float(y[i,0]), landing_north_m=float(y[i,1]),
                       landing_vertical_mps=float(-y[i,5]), landing_mass_kg=float(mass[i]),
                       recovery_method='vector RK4 from native first deployment', recovery_dt_s=dt)
            result.append(out)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', default='results/native-ascents.jsonl')
    parser.add_argument('--output', default='results/landing-results.jsonl')
    parser.add_argument('--dt', type=float, default=.05)
    args = parser.parse_args()
    rows = [json.loads(s) for s in (ROOT/args.input).read_text().splitlines()]
    result = recover(rows, args.dt)
    with (ROOT/args.output).open('w') as f:
        for r in result: f.write(json.dumps(r, separators=(',',':'))+'\n')
    print(f'Completed {len(result)} recovery trajectories at dt={args.dt} s', flush=True)
