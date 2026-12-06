"""Write reproducible study notes and audit data from the completed native ensemble."""
from pathlib import Path
import hashlib
import json
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
s=json.loads((ROOT/'results/summary.json').read_text())
rows=[json.loads(line) for line in (ROOT/'results/native-flights.jsonl').read_text().splitlines()]
pilot=[json.loads(line) for line in (ROOT/'results/pilot.jsonl').read_text().splitlines()]
for r in pilot:
    if r['regime']=='mean20':
        rerun=next(x for x in rows if x['stage']==r['stage'] and x['case_id']==r['case_id'])
        assert rerun==r, 'Pilot and ensemble differ'
calm={r['stage']:r for r in pilot if r['regime']=='calm'}
assert all(r['outcome']=='complete' for r in calm.values())
# Independently archived native main-only booster reference, same source and engine.
assert abs(calm['Booster']['apogee_agl_m']-4736.48410499245)<1e-7
assert abs(calm['Booster']['landing_time_s']-683.7264595845014)<1e-7
assert abs(calm['Booster']['landing_mass_kg']-29.4170355842)<1e-8
stats={}
for stage in ['Booster','Sustainer']:
    group=[r for r in rows if r['stage']==stage]
    success=[r for r in group if r['outcome']=='complete']
    failures=[r for r in group if r['outcome']!='complete']
    abort_times=[e['time_s'] for r in failures for e in r['events'] if e['type']=='SIM_ABORT']
    assert len(success)+len(failures)==2000
    assert len(abort_times)==len(failures), 'Incomplete outcomes require separate explanation'
    radii=np.array([np.hypot(r['landing_east_m'],r['landing_north_m'])/1609.344 for r in success])
    rng=np.random.default_rng(20261206)
    boot=np.percentile(rng.choice(radii,size=(2000,len(radii)),replace=True),95,axis=1)
    stats[stage]={'attempts':len(group),'complete':len(success),'sim_aborts':len(failures),
                  'abort_time_range_s':[min(abort_times),max(abort_times)],
                  'conditional_r95_bootstrap_interval_miles':np.percentile(boot,[2.5,97.5]).tolist(),
                  'calm':calm[stage]}
(ROOT/'results/verification.json').write_text(json.dumps({'pilot_reproducibility':'passed',
    'booster_previous_native_reference':'passed','stage_event_and_population_checks':'passed',
    'stages':stats},indent=2)+'\n')
b=s['stages']['Booster'];u=s['stages']['Sustainer']
text=f'''# Iris recovery dispersion: paired stronger-wind study

**Superseded:** the [solver-corrected rerun](../iris_recovery_20mph_solverfix_20261206/README.md) uses the confirmed 20 ft guide and retains the full wind population. These older orange-marker plots retain the original filtered results for audit only.

6 December 2026. Two PDF deliverables, with satellite imagery, launch-relative miles, and speeds in ft/s:

- [Booster main-only dispersion](figures/iris-booster-dispersion-20mph.pdf)
- [Sustainer drogue/main dispersion](figures/iris-sustainer-dispersion-20mph.pdf)

The requested nominal mean wind is **29.33 ft/s** (the requested 20 mph case). The reference height is **0.006214 miles above ground**. Both figures use the same map scale and launch origin. All figures use Matplotlib's PGF backend, real pdfLaTeX, `text.usetex=True`, and Latin Modern serif. PNG previews are rendered from these exact PDFs.

## Results and limits

| Stage | Complete landings / attempts | Median radius (miles) | 95th-percentile radius (miles) | Median vertical touchdown (ft/s) |
|---|---:|---:|---:|---:|
| Booster, main at apogee | {b['complete']:,} / 2,000 | {b['r50_miles']:.3f} | {b['r95_miles']:.3f} | {b['median_vertical_touchdown_fts']:.2f} |
| Sustainer, drogue/main | {u['complete']:,} / 2,000 | {u['r50_miles']:.3f} | {u['r95_miles']:.3f} | {u['median_vertical_touchdown_fts']:.2f} |

These are **conditional footprints of completed native flights**, assuming successful deployment. Solver-aborted attempts have no landing prediction and do not appear as zero-distance landings. The completed booster and sustainer groups have mean reference winds of **{b['completed_mean_reference_wind_fts']:.2f}** and **{u['completed_mean_reference_wind_fts']:.2f} ft/s**, respectively, below the nominal population mean. Stronger-wind cases are preferentially excluded. Consequently, these circles do **not** establish 95% containment for the full requested wind population, and the excluded counts are not physical failure probabilities.

The installed MIT v6.6 engine retains the early rod-exit tumble criterion discussed in [OpenRocket issue 3183](https://github.com/openrocket/openrocket/issues/3183). The selected source launch guide remains unchanged. Exact abort messages and times are retained in the native output and validation JSON. Neither the source launch system nor the engine's stability handling was silently changed to obtain more landing points. Opening reliability, inflation dynamics, strength, terrain interception, property access and a launch-day forecast are not established by these plots.

## Configuration and method

The repository was fetched on 6 December. The latest Iris model is still `simulation_work/generic/openrocket/OpenRocket2026/2627_official/20267.twostager.iteration5.ork`, selected Simulation 3 (`c8185fc3-f485-4d61-82c2-6ed53a72244c`). The copied original ORK is unchanged. Exact O7453 booster and N4519 sustainer motor exports/digests are loaded and checked. Input hashes and source commits are in `inputs/provenance.json`; the engine and Java source hashes are in `results/engine.json`.

There are **2,000 paired native launch-to-ground attempts**, yielding 4,000 stage outcomes. Both branches are integrated, including full-stack ascent, stage separation, sustainer ignition, each stage's coast and apogee, recovery events and ground hit. Neither apogee position nor height is prescribed, and the prior booster landing points are not scaled. Completed native event sequences are checked for the exact requested recovery devices, stage separation, ground hit and, for the sustainer, both motor ignitions.

- **Booster:** requested 10 ft circular main, Cd 1.6, opening at apogee with zero configured delay; drogue never deploys. Six lines of the previously specified length are retained. Source lumped mass budget remains unchanged: no assumed mass credit for removing drogue hardware. The canopy diameter corresponds to 0.001894 miles.
- **Sustainer:** unchanged source drogue diameter 0.000758 miles (4 ft), Cd 0.55, opening at apogee; main diameter 0.001561 miles (8.24 ft), Cd 1.6, opening at 0.284091 miles AGL with zero configured delay. Both remain deployed after the main event. Source recovery mass budget, materials and lines are retained.
- Both stages' parachute components have explicit zero mass overrides in the source; separate lumped components account for packed recovery mass. Native stage masses are archived without a new canopy mass estimate.
- URRG launch: MGRS `18TUN2061530290`, latitude 42.70416776971639, longitude -77.19029501648315; ground 0.166902 miles MSL. The source vertical guide is 0.000621 miles. ISA atmosphere, flat geodesy, no FC extension, deterministic engine seed 12345, nominal native time step 0.05 s, source maximum time 1,200 s. Ground is a flat plane at pad elevation.

Wind cases retain the original PCG64 seed 20261203, 2,000 common base draws, directions and shear parameters. Reference speeds from the prior moderate group are multiplied by two. They follow a Weibull distribution with shape 2 and nominal mean 29.3333 ft/s. Meteorological wind-from direction is uniform over 360 degrees. Speed factor aloft is uniform from 1 to 2.5; direction turn is normal with standard deviation 25 degrees. Between the reference height and 3.030303 miles AGL, speed and direction vary linearly with altitude; outside those heights they remain at the endpoint values. The profile is fixed during each flight: **no time-varying turbulence, gusts, vertical wind, or measured forecast**. Native OpenRocket's wind convention is explicitly respected by the listener.

The stronger-wind ensemble uses the same source guidance and model assumptions as the prior study. At the sustainer's greater height, the assumed wind above the shear cap remains constant; this is a controlled illustrative scenario, not a realistic atmosphere forecast. The native ISA model handles the higher atmosphere; the booster-only tropospheric recovery approximation is not reused for the sustainer.

Circles are empirical percentiles of horizontal distance from the launch pad, not Gaussian confidence ellipses. Every plotted landing and apogee lies inside the frame. Bootstrap intervals in `results/verification.json` quantify finite completed-sample variation only; they do not correct selection bias or model uncertainty. Pilot cases are reproduced in the full ensemble, and the calm booster result matches the independently archived native reference.

## Imagery, files and reproduction

The satellite-view basemap is cached [USDA/USGS The National Map orthoimagery](https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer?f=pjson), primarily NAIP aerial photography. It is projected in WGS84 azimuthal equidistant coordinates centered on the URRG pad. It is not a newly acquired satellite scene. Projection, request, image hash, service metadata and returned extent are archived under `inputs/imagery/`. There is no generated imagery or Web Mercator ground-scale approximation.

`results/native-flights.jsonl` preserves all stage outcomes and event histories in engine-native SI units. `results/*-landings-imperial.csv` provides complete landing data in miles and ft/s; missing outcomes remain explicitly recorded in the native file. `results/summary.json` provides the quantities shown on the PDFs. `figures/` contains the two final PDFs, editable PGF sources and PDF-rendered PNG previews. No slide deck is required for this request.

From this directory, with Java 17, the exact MIT v6.6 engine JAR, NumPy, Matplotlib, Pillow, pdfLaTeX/Latin Modern and Poppler installed:

```bash
export OR_JAR=/path/to/OpenRocket-MIT-v6.6.jar
python3 source/run_native.py
python3 source/plot_dispersion.py
python3 source/finalize.py
```

The runner uses eight workers and resumes only completed batches with matching input, source and engine hashes. The cached imagery makes plot reproduction independent of network access. `inputs/pilot-cases.csv` and `results/pilot.jsonl` preserve the calm and first five wind checks; compile/run `source/NativeRecovery.java` with that cases file to reproduce them. The source engine uses SI internally; display conversions use exact international feet and statute miles.
'''
(ROOT/'README.md').write_text(text)
print('Wrote study notes and verification audit.')
