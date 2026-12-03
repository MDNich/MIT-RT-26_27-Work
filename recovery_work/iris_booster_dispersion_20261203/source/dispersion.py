"""Conditional Iris booster recovery: vector drag, ISA density, prescribed winds.

This is a recovery-only point-mass solver, independently checked against native
OpenRocket. It does not predict the powered-flight/apogee horizontal offset.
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


def run(p, cda_mass, main_h=MAIN_H, dt=DT, trace=False, initial_vxy=(0., 0.)):
    """Start at 16,000 ft AGL apogee; configured delay before drogue opens."""
    y = np.zeros((len(p), 6))
    y[:, :2] = np.array(initial_vxy) * DELAY
    y[:, 2] = H - .5 * gravity(H) * DELAY**2
    y[:, 3:5] = initial_vxy
    y[:, 5] = -gravity(H) * DELAY
    t = np.full(len(p), DELAY)
    main, tm, tr1 = segment(y, t, main_h, p, cda_mass[0], dt, trace)
    ground, tg, tr2 = segment(main, tm, 0., p, cda_mass[1], dt, trace)
    rows = np.column_stack((ground[:, :2], np.linalg.norm(ground[:, :2], axis=1),
                            tg, tm, tg-tm, -main[:, 5], -ground[:, 5],
                            np.linalg.norm(main[:, :2], axis=1)))
    tr = np.vstack((np.array([0., 0., 0., H, *initial_vxy, 0.]), tr1, tr2)) if trace else None
    return rows, tr


COLS = ['east_m', 'north_m', 'radius_m', 'descent_time_s', 'main_time_s',
        'main_duration_s', 'main_opening_vertical_mps', 'landing_vertical_mps', 'main_radius_m']


def write_csv(path, headers, rows):
    with open(path, 'w', newline='') as f:
        w = csv.writer(f); w.writerow(headers); w.writerows(rows)


def stats(a):
    return {name: {f'p{q:02d}': float(np.percentile(a[:, i], q)) for q in [5, 50, 95, 99]}
            for i, name in enumerate(COLS)}


def main():
    audit = json.loads((ROOT/'results/native_audit.json').read_text())
    mass = audit['updated_booster_burnout_mass_kg']
    source_chutes = {p['name']: p for p in audit['source_booster_parachutes']}
    drogue = source_chutes['Boost Drogue Parachute']
    main = source_chutes['Boost Main Parachute']
    assert drogue['deploy_event'] == 'APOGEE' and drogue['deploy_delay_s'] == DELAY
    assert main['deploy_event'] == 'ALTITUDE' and abs(main['deploy_altitude_m']-MAIN_H) < 1e-9
    assert abs(audit['native_booster_landing_mass_kg']-mass) < 1e-9
    cda_d = drogue['cd'] * drogue['area_m2']
    cda_m = 1.6 * main['area_m2']
    models = {
        'ork_geometry': (cda_d/mass, (cda_d+cda_m)/mass),
        'target_100_25': (2*gravity(0)/(density(0)*(100*FT)**2),
                          2*gravity(0)/(density(0)*(25*FT)**2))}
    rng = np.random.Generator(np.random.PCG64(SEED))
    # Common random draws across regimes/model variants make comparisons paired.
    unit_speed = rng.weibull(2, N) / math.gamma(1.5)
    bearing = rng.uniform(0, 2*np.pi, N)
    gain = rng.uniform(1, 2.5, N)
    turn = rng.normal(0, np.radians(25), N)
    ensembles, results, rows = {}, {}, []
    params = {}
    for label, mean in [('light',5), ('moderate',10), ('breezy',15)]:
        p = np.column_stack((unit_speed * mean * MPH, bearing, gain, turn))
        params[label] = p
        for model, cda_mass in models.items():
            print('Running', label, model, flush=True)
            a, _ = run(p, cda_mass)
            ensembles[label, model] = a
            results[f'{label}/{model}'] = stats(a)
            for i in range(N):
                rows.append([label, model, i, *p[i], *a[i]])
    write_csv(ROOT/'results/ensemble.csv',
              ['regime','model','case_id','wind10_mps','wind_from_rad','aloft_gain','turn_rad',*COLS], rows)
    calm = np.array([[0., 0., 1., 0.]])
    nominal = {}
    for model, c in models.items():
        a, tr = run(calm, c, trace=True)
        nominal[model] = dict(zip(COLS, a[0].tolist()))
        write_csv(ROOT/f'results/nominal_{model}.csv', ['time_s','east_m','north_m','height_m','vx_mps','vy_mps','vz_mps'], tr)
    sensitivity = []
    # Paired moderate-wind cases at alternative main event altitudes; no opening-load claims.
    for alt_ft in [500,1000,1500,2000,3000]:
        for model, c in models.items():
            a = ensembles['moderate',model] if alt_ft == 1500 else run(params['moderate'], c, alt_ft*FT)[0]
            sensitivity.append([model, alt_ft, *np.percentile(a[:,2],[50,95]), *np.percentile(a[:,3],[50,95])])
    write_csv(ROOT/'results/main_altitude_sensitivity.csv', ['model','main_agl_ft','radius_p50_m','radius_p95_m','time_p50_s','time_p95_s'], sensitivity)

    verification = {}
    # Event handling and step-size convergence against 4x finer steps.
    for model, c in models.items():
        p = params['breezy'][:64]
        fine, _ = run(p, c, dt=.0125)
        base = ensembles['breezy',model][:64]
        verification[f'{model}_dt_0.05_vs_0.0125'] = {
            'max_landing_position_difference_m': float(np.max(np.linalg.norm(fine[:,:2]-base[:,:2],axis=1))),
            'max_time_difference_s': float(np.max(abs(fine[:,3]-base[:,3]))),
            'max_landing_speed_difference_mps': float(np.max(abs(fine[:,7]-base[:,7])))}
        assert np.max(np.linalg.norm(fine[:,:2]-base[:,:2],axis=1)) < .02
        assert np.max(abs(fine[:,3]-base[:,3])) < .005
        assert nominal[model]['radius_m'] == 0.

    # Closed-form constant-density terminal descent + perfect wind entrainment.
    p = np.array([[10., np.pi, 1., 0.]])
    y0 = np.array([[0.,0.,1000.,0.,10.,-25*FT]])
    end, t, _ = segment(y0, np.array([0.]), 0., p, models['target_100_25'][1], const_rho=density(0))
    error = max(abs(t[0]-1000/(25*FT)), abs(end[0,1]-10*1000/(25*FT)))
    verification['constant_density_analytic_max_abs_error'] = float(error)
    assert error < 1e-7
    # A wind FROM east must move the rocket west; rotation symmetry must hold.
    west, _ = run(np.array([[10.,np.pi/2,1.,0.]]), models['ork_geometry'])
    south, _ = run(np.array([[10.,0.,1.,0.]]), models['ork_geometry'])
    assert west[0,0] < 0 and abs(west[0,1]) < 1e-8
    assert abs(west[0,0]-south[0,1]) < 1e-7
    verification['zero_wind_zero_drift_and_from_bearing_checks'] = 'passed'

    # Native OR cross-check begins at its actual drogue event, retaining native
    # velocity and event heights. This isolates descent physics from ascent.
    native = np.genfromtxt(ROOT/'results/native_booster.csv', delimiter=',', names=True)
    ev = audit['native_events']
    td = next(e['time_s'] for e in ev if e['type']=='RECOVERY_DEVICE_DEPLOYMENT' and e['source']=='Boost Drogue Parachute')
    tm = next(e['time_s'] for e in ev if e['type']=='RECOVERY_DEVICE_DEPLOYMENT' and e['source']=='Boost Main Parachute')
    tg = next(e['time_s'] for e in ev if e['type']=='GROUND_HIT')
    y0 = np.array([[np.interp(td,native['time_s'],native[k]) for k in ['east_m','north_m','altitude_agl_m','vx_mps','vy_mps','vz_mps']]])
    mh = np.interp(tm, native['time_s'], native['altitude_agl_m'])
    b, t1, tr1 = segment(y0, np.array([td]), mh, calm, models['ork_geometry'][0], dt=.025, trace=True)
    b, t2, tr2 = segment(b, t1, 0., calm, models['ork_geometry'][1], dt=.025, trace=True)
    verification['native_openrocket_reference'] = {
        'native_apogee_ft': audit['native_booster_apogee_m']/FT,
        'native_main_event_height_m': float(mh),
        'native_drogue_to_ground_time_s': tg-td, 'solver_drogue_to_ground_time_s': float(t2[0]-td),
        'time_relative_error': float((t2[0]-tg)/(tg-td)),
        'main_event_time_difference_s': float(t1[0]-tm),
        'landing_vertical_speed_difference_mps': float(-b[0,5] + audit['native_booster_landing_vertical_mps'])}
    assert abs((t2[0]-tg)/(tg-td)) < .005
    assert abs(-b[0,5] + audit['native_booster_landing_vertical_mps']) < .02
    write_csv(ROOT/'results/native_comparison.csv', ['time_s','east_m','north_m','height_m','vx_mps','vy_mps','vz_mps'], np.vstack((tr1,tr2)))
    # Quantify finite-sample precision separately from uncertain weather assumptions.
    bs_rng = np.random.default_rng(SEED+1)
    a = ensembles['moderate','ork_geometry'][:,2]
    q = np.percentile(a[bs_rng.integers(0,N,(1000,N))],95,axis=1)
    verification['moderate_ork_p95_bootstrap_95pct_interval_m'] = np.percentile(q,[2.5,97.5]).tolist()
    # Unspecified apogee lateral momentum: +/- 30 m/s sensitivity in 10 mph wind.
    momentum = []
    for v in [-30.,0.,30.]:
        a, _ = run(np.array([[10*MPH,3*np.pi/2,1.75,0.]]), models['ork_geometry'], initial_vxy=(v,0.))
        momentum.append({'initial_east_mps':v,'landing_east_m':float(a[0,0])})
    verification['initial_horizontal_velocity_sensitivity'] = momentum
    verification['all_finite_positive_flight_times'] = all(np.isfinite(a).all() and np.all(a[:,3]>a[:,4]) and np.all(a[:,7]>0) for a in ensembles.values())
    assert verification['all_finite_positive_flight_times']

    summary = {
        'seed':SEED, 'samples_per_regime_per_model':N, 'models':models,
        'mass_kg':mass, 'ground_density_kg_m3':float(density(0)),
        'apogee_agl_ft':16000, 'main_agl_ft':1500, 'drogue_delay_s':DELAY,
        'drogue_cd':drogue['cd'], 'drogue_diameter_in':drogue['diameter_m']/.0254,
        'main_cd':1.6, 'main_diameter_ft':main['diameter_m']/FT, 'main_fabric_kg_m2':1.1*.028349523125/.9144**2,
        'predicted_equilibrium_drogue_ground_fts':float(np.sqrt(2*gravity(0)/(density(0)*models['ork_geometry'][0]))/FT),
        'predicted_equilibrium_combined_main_ground_fts':float(np.sqrt(2*gravity(0)/(density(0)*models['ork_geometry'][1]))/FT),
        'main_equivalent_diameter_for_25fts_fixed_mass_ft':float(np.sqrt(4*(models['target_100_25'][1]*mass-cda_d)/(1.6*np.pi))/FT),
        'nominal':nominal, 'ensemble_statistics':results, 'verification':verification,
        'software':{'python':sys.version,'numpy':np.__version__,'platform':platform.platform()}}
    (ROOT/'results/summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    (ROOT/'results/verification.json').write_text(json.dumps(verification,indent=2)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k not in ['ensemble_statistics','verification','software']},indent=2))
    print('Verification:',json.dumps(verification,indent=2))


if __name__ == '__main__':
    main()
