"""Main-only recovery coupled to the archived native launch-to-apogee states.

The 10 ft / Cd=1.6 hardware case is primary. A smaller circular canopy giving
25 ft/s at URRG ground density is a sizing reference, not a replacement input.
All endpoints retain the native launch-pad origin. Failed ascents stay missing.
"""
from pathlib import Path
import csv
import hashlib
import json
import math
import numpy as np
from recovery_physics import density, gravity, wind, segment, FT, ELEV, LAT, LON

ROOT = Path(__file__).resolve().parents[1]
REGIMES = ['light', 'moderate', 'breezy']
VARIANTS = ['baseline', 'main10', 'main25_reference']
WIND = ['wind10_mps', 'wind_from_rad', 'aloft_gain', 'turn_rad']


def write_csv(path, rows, fields=None):
    with path.open('w') as f:
        w = csv.DictWriter(f, fieldnames=fields or list(rows[0]), lineterminator='\n')
        w.writeheader(); w.writerows(rows)


def initial(rows):
    y = np.array([[float(r[f]) for f in ['apogee_east_m', 'apogee_north_m',
                  'apogee_agl_m', 'apogee_vx_mps', 'apogee_vy_mps']] + [0.] for r in rows])
    # Vertical velocity is zero at the physical turning point. Stored native
    # coordinates/horizontal velocity come from its maximum-altitude sample.
    t = np.array([float(r['apogee_time_s']) for r in rows])
    p = np.array([[float(r[f]) for f in WIND] for r in rows])
    return y, t, p


def main():
    manifest = json.loads((ROOT / 'inputs/study-provenance.json').read_text())
    for name, expected in manifest['reference_hashes'].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected, name
    source = list(csv.DictReader((ROOT / 'inputs/reference/fullflight.csv').open()))
    ok = [r for r in source if r['outcome'] == 'complete']
    assert len(source) == 6000 and len(ok) == 3577
    assert len({(r['regime'], r['case_id']) for r in source}) == len(source)
    audit = json.loads((ROOT / 'inputs/reference/native_audit.json').read_text())
    mass = audit['updated_booster_burnout_mass_kg']
    cd = 1.6
    required_cda = float(2 * mass * gravity(0) / (density(0) * (25 * FT)**2))
    d25 = math.sqrt(4 * required_cda / (math.pi * cd))
    params = {
        'main10': {'diameter_m': 10 * FT, 'cd': cd},
        'main25_reference': {'diameter_m': d25, 'cd': cd},
    }
    for v in params.values():
        v['area_m2'] = math.pi * v['diameter_m']**2 / 4
        v['cda_m2'] = v['area_m2'] * v['cd']
        v['ground_terminal_fts'] = float(np.sqrt(2 * mass * gravity(0) / (density(0) * v['cda_m2'])) / FT)
    config = {'mass_kg': mass, 'ground_density_kg_m3': float(density(0)),
              'ground_gravity_mps2': float(gravity(0)), 'variants': params,
              'launch_lat': LAT, 'launch_lon': LON, 'ground_msl_m': ELEV}
    (ROOT / 'results/config.json').write_text(json.dumps(config, indent=2) + '\n')
    y0, t0, p = initial(ok)
    airspeed = np.linalg.norm(y0[:, 3:] - wind(y0[:, 2], p), axis=1)
    outcomes = {}
    for name, cfg in params.items():
        print('Integrating', name, len(ok), 'native apogee states', flush=True)
        y, t, _ = segment(y0, t0, 0., p, cfg['cda_m2'] / mass, dt=.05)
        assert np.isfinite(y).all() and np.all(t > t0) and np.all(y[:, 5] < 0)
        outcomes[name] = (y, t)

    cohort = {(r['regime'], r['case_id']): i for i, r in enumerate(ok)}
    allrows = []
    for name in VARIANTS:
        for r in source:
            row = {k: r[k] for k in ['regime', 'case_id', *WIND, 'apogee_time_s',
                   'apogee_agl_m', 'apogee_east_m', 'apogee_north_m', 'apogee_vx_mps', 'apogee_vy_mps']}
            row = {'variant': name, **row, 'outcome': 'ascent_incomplete'}
            values = dict.fromkeys(['landing_time_s', 'landing_east_m', 'landing_north_m',
                                    'pad_radius_m', 'descent_time_s', 'landing_vertical_mps',
                                    'apogee_airspeed_mps'], float('nan'))
            if r['outcome'] == 'complete':
                i = cohort[(r['regime'], r['case_id'])]
                if name == 'baseline':
                    x, north, time, vz = (float(r[f]) for f in
                        ['landing_east_m', 'landing_north_m', 'landing_time_s', 'landing_vertical_mps'])
                else:
                    y, t = outcomes[name]; x, north, time, vz = y[i, 0], y[i, 1], t[i], -y[i, 5]
                values.update(landing_time_s=float(time), landing_east_m=float(x), landing_north_m=float(north),
                              pad_radius_m=float(math.hypot(x, north)), descent_time_s=float(time-t0[i]),
                              landing_vertical_mps=float(vz), apogee_airspeed_mps=float(airspeed[i]))
                row['outcome'] = 'complete'
            allrows.append({**row, **values})
    write_csv(ROOT / 'results/ensemble.csv', allrows)

    summary = {'configuration': config, 'reference_attempts': len(source), 'usable_native_ascents': len(ok),
               'excluded_native_ascents': len(source)-len(ok),
               'method': 'Native launch-to-apogee states + RK4 vector-drag recovery; native validation separately archived',
               'apogee_vz_assumption': 'Zero at turning point; other initial coordinates/velocities from native maximum-altitude sample',
               'statistics': {}, 'nominal': {}}
    rng = np.random.Generator(np.random.PCG64(20261204))
    for name in VARIANTS:
        summary['statistics'][name] = {}
        for regime in REGIMES:
            group = [r for r in allrows if r['variant'] == name and r['regime'] == regime]
            good = [r for r in group if r['outcome'] == 'complete']
            stat = {'attempted': len(group), 'completed': len(good), 'excluded_ascent': len(group)-len(good)}
            for field in ['pad_radius_m', 'descent_time_s', 'landing_vertical_mps', 'apogee_airspeed_mps']:
                a = np.array([r[field] for r in good])
                stat[field] = {f'p{q}': float(np.percentile(a, q)) for q in [5, 50, 95]}
            a = np.array([r['pad_radius_m'] for r in good])
            boot = [np.percentile(rng.choice(a, len(a), replace=True), 95) for _ in range(1000)]
            stat['r95_bootstrap_95pct_interval_m'] = list(map(float, np.percentile(boot, [2.5, 97.5])))
            stat['maximum_radius_m'] = float(a.max())
            summary['statistics'][name][regime] = stat

    # Retain a calm trajectory for each design, using its native apogee state.
    calm = next(r for r in csv.DictReader((ROOT / 'inputs/reference/calm_check.csv').open()) if r['regime'] == 'calm')
    yc, tc, pc = initial([calm])
    chutes = {r['name']: r for r in audit['source_booster_parachutes']}
    cda_d = chutes['Boost Drogue Parachute']['area_m2'] * chutes['Boost Drogue Parachute']['cd']
    cda_main_old = chutes['Boost Main Parachute']['area_m2'] * 1.6
    for name in VARIANTS:
        if name == 'baseline':
            y, t, tr1 = segment(yc, tc, 457.2, pc, cda_d/mass, trace=True)
            y, t, tr2 = segment(y, t, 0., pc, (cda_d+cda_main_old)/mass, trace=True)
            tr = np.vstack([tr1, tr2])
        else:
            y, t, tr = segment(yc, tc, 0., pc, params[name]['cda_m2']/mass, trace=True)
        summary['nominal'][name] = {'apogee_time_s': float(tc[0]), 'apogee_agl_m': float(yc[0, 2]),
                                  'landing_time_s': float(t[0]), 'descent_time_s': float(t[0]-tc[0]),
                                  'landing_vertical_fts': float(-y[0, 5]/FT)}
        fields = ['time_s', 'east_m', 'north_m', 'height_m', 'vx_mps', 'vy_mps', 'vz_mps']
        write_csv(ROOT / f'results/nominal_{name}.csv', [dict(zip(fields, a)) for a in tr], fields)

    # Numerical convergence at diverse nonzero native initial states.
    verification = {}
    ix = np.linspace(0, len(ok)-1, 16).astype(int)
    for name, cfg in params.items():
        print('Refining time step for', name, flush=True)
        fine_y, fine_t, _ = segment(y0[ix], t0[ix], 0., p[ix], cfg['cda_m2']/mass, dt=.0125)
        base_y, base_t = outcomes[name]
        err = np.linalg.norm(fine_y[:, :2]-base_y[ix, :2], axis=1)
        terr = abs(fine_t-base_t[ix])
        verification[name+'_step_refinement'] = {'cases': len(ix), 'base_dt_s': .05, 'fine_dt_s': .0125,
            'maximum_endpoint_difference_m': float(err.max()), 'maximum_time_difference_s': float(terr.max())}
        assert err.max() < .02 and terr.max() < .01
        vt = cfg['ground_terminal_fts'] * FT
        y = np.array([[0., 0., 1000., 0., 5., -vt]])
        end, t, _ = segment(y, np.array([0.]), 0., np.array([[5., math.pi, 1., 0.]]),
                            cfg['cda_m2']/mass, const_rho=density(0))
        error = max(abs(t[0]-1000/vt), abs(end[0, 1]-5*1000/vt))
        assert error < 1e-7
        verification[name+'_analytic_terminal_error'] = float(error)
    # Check that the continuation reproduces the archived two-chute endpoints.
    y, t, _ = segment(y0, t0, 457.2, p, cda_d/mass)
    y, t, _ = segment(y, t, 0., p, (cda_d+cda_main_old)/mass)
    native_xy = np.array([[float(r['landing_east_m']), float(r['landing_north_m'])] for r in ok])
    error = np.linalg.norm(y[:, :2]-native_xy, axis=1)
    verification['baseline_continuation_vs_native'] = {
        'cases': len(ok), 'maximum_endpoint_difference_m': float(error.max()),
        'p95_endpoint_difference_m': float(np.percentile(error, 95)),
        'note': 'Different native altitude-event stepping; comparison baseline retains original native endpoints.'}
    assert error.max() < 10
    verification['all_7154_new_recoveries_reached_ground'] = True
    verification['failed_ascents_retained_without_landing_coordinates'] = True
    (ROOT / 'results/verification.json').write_text(json.dumps(verification, indent=2)+'\n')
    (ROOT / 'results/summary.json').write_text(json.dumps(summary, indent=2)+'\n')

    # Deterministic complete-flight validation: calm, spatial/wind-profile extremes,
    # and two source abort controls. Every selection is archived and reproducible.
    selected = [calm]
    for regime in REGIMES:
        group = [r for r in ok if r['regime'] == regime]
        ranked = sorted(group, key=lambda r: float(r['pad_radius_m']))
        choices = [ranked[0], ranked[len(ranked)//2], ranked[-1],
                   max(group, key=lambda r: float(r['aloft_gain'])),
                   min(group, key=lambda r: float(r['turn_rad'])),
                   max(group, key=lambda r: float(r['turn_rad']))]
        selected.extend({r['case_id']: r for r in choices}.values())
    selected.extend([next(r for r in source if r['regime'] == regime and r['outcome'] != 'complete')
                     for regime in ['light', 'breezy']])
    validation_cases = []
    for r in selected:
        for name, cfg in params.items():
            validation_cases.append({k: v for k, v in {
                'variant': name, 'regime': r['regime'], 'case_id': r['case_id'],
                **{f: r[f] for f in WIND}, 'diameter_m': cfg['diameter_m'], 'cd': cfg['cd'],
                'expected_complete': r['outcome'] == 'complete'}.items()})
    write_csv(ROOT / 'results/native/cases.csv', validation_cases)
    print(json.dumps({'config': config, 'nominal': summary['nominal'], 'checks': verification}, indent=2), flush=True)


if __name__ == '__main__':
    main()
