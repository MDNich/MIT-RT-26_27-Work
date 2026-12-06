# Iris iteration 6 recovery dispersion at 20 and 25 ft/s

6 December 2026. Four deliverables: booster and sustainer dispersion at each
nominal mean reference wind. Final PDFs are under `scenarios/20fts/figures/`
and `scenarios/25fts/figures/`. Speeds on the figures are ft/s and distances
are statute miles. Orange landings, all apogees, launch-pad-centered 50th and
95th percentile circles, and the same map scale are shown on every figure.
Matplotlib uses its PGF backend with real pdfLaTeX and Latin Modern serif;
PNG previews are rendered from the final PDFs.

## Final results

| Mean wind (ft/s) | Stage | Landings | R50 (miles) | R95 (miles) |
|---:|---|---:|---:|---:|
| 20 | Booster | 200 | 2.755 | 7.245 |
| 20 | Sustainer | 200 | 1.824 | 6.104 |
| 25 | Booster | 200 | 3.444 | 9.104 |
| 25 | Sustainer | 200 | 2.336 | 8.186 |

All 800 stage trajectories completed, with zero exclusions and zero native
coasting tumbles. Across eight independent native-to-ground checks, the
largest landing difference from recovery continuation was **0.01249 miles**
(about 66 ft); the largest relative difference was 0.188% of native radius.
Halving the recovery step changed landings by at most 0.00000122 miles.
Validation requires both absolute error below 0.02 miles and relative error
below 0.5%. Native recovery uses Euler integration; continuation uses RK4.
All measured differences are retained in `results/validation.json`.

## Inputs and changes

The source is the user-supplied `20267.twostager.iteration6.ork`, archived
unchanged under `inputs/`. The initial iteration 5 runs were stopped when
this file arrived; none of their results is used. The user reduced each wind ensemble to 200 paired native simulations of
booster and sustainer. Completed iteration 6 cases are reused by exact input
identity; no iteration 5 results are used.

Iteration 6 changes the fin geometry, body lengths and sustainer ignition
delay (4 seconds after booster burnout). Its O7453 and N4519 motor digests
match the archived thrust curves. The simulation is `Altitude vs Time`,
configuration `c8185fc3-f485-4d61-82c2-6ed53a72244c`.

The launch guide is vertical and 20 ft long. The ORK's FAR launch latitude,
longitude, elevation, spherical geodesy, temperature and pressure are retained.
The pad is **35.34754011132535 N, 117.8102016098921 W**, MGRS
**11S MV 26380 11886**, at 2,048 ft MSL. The saved atmosphere uses a ground
temperature of 305.372222 K and pressure of 96,512.0865 Pa. This differs from
the preceding URRG simulation whose offsets were only overlaid on FAR.
The earlier user-supplied plus-code center, `857485WR+VP`, is near this pad;
the new maps use the actual iteration 6 launch coordinates as their origin.

The requested booster recovery scenario is applied explicitly: no drogue,
10 ft main, Cd 1.6, at native booster apogee, with six 10 ft lines and no delay.
Iteration 6 has both booster devices disabled for this motor configuration;
the study override enables only that main. The lumped mass budget is retained.
Sustainer recovery remains as saved: 4 ft drogue, Cd 0.55, at apogee, then
8.24 ft main, Cd 1.6, at 1,500 ft AGL; both remain deployed after main opening.

For efficient batch loading, `Iris-iteration6-compute.ork` omits cached flight
data and the output-only dynamic-pressure expression. Preparation asserts that
the entire rocket component tree and simulation conditions are unchanged.
This does not reuse any saved trajectory. Hashes of the original and derived
files are recorded in `inputs/provenance.json`.

## Wind sampling and calculation

A fixed 200-case subset of the previous 2,000 normalized draws is used, with
reference speeds rescaled to nominal means of **20 ft/s** and **25 ft/s**.
The retained IDs are `20*j+k`, with `j=0..39` and `k=0..4`: the first 40
draws of five interleaved simulation streams. Selection depends only on case
ID, never the wind strength, result, runtime or presence of a tumble. Every
selected case must finish. The same IDs are used at both wind speeds.
These are new flight integrations, not scaled landing positions. The realized
finite-sample means are 20.29935 and 25.37419 ft/s, respectively. The population is
Weibull shape 2, with the original PCG64 seed 20261203, uniform wind-from
direction, aloft multiplier uniform from 1 to 2.5, and normally distributed
direction turn with standard deviation 25 degrees. Direction, shear and turn
remain paired between wind scenarios and stages.

The mean reference height is 10 m AGL (0.006214 miles); linear shear reaches
its cap at 16,000 ft AGL (3.030303 miles). Above that, wind remains constant.
There are no temporal gusts, turbulence or vertical winds. Only the wind
profile varies across ensemble members; no mass, drag or thrust dispersions
are enabled.

The corrected OpenRocket MIT engine is the same validated JAR as the preceding
study (SHA-256 `17ecb4e2b85839dbcc31e6714b1c2caa61cf9f4426f8dc6d6a0a9f00e5836427`).
Native integration covers launch, separation, staging, coast and the exact
first recovery deployment state. Its actual no-FC ascent step is 0.0025 s.
Ten native workers share the ten available CPU cores; each Java worker has
one active processor and serial garbage collection to avoid nested worker
oversubscription. The two wind scenarios are interleaved across all batches.

After first deployment, vector RK4 integrates recovery with a 0.05 s step.
The native initial position, velocity, mass and deployed CdA are retained.
The atmosphere table is exported from the iteration 6 native atmospheric
model, including its nonstandard ground temperature and pressure. Gravity
and Coriolis terms follow the native spherical-geodesy landing stepper.
The sustainer main and ground events are interpolated. Ground is a horizontal
surface at launch elevation; the satellite image does not provide terrain.

Median- and maximum-wind cases from the parent 2,000-draw population at both
speeds also run entirely in native
OpenRocket to ground. Validation compares their landings with the recovery
continuation and halves the recovery step. All 200 selected cases per stage must
complete with the expected deployment sequence; any abort prevents publication
of a filtered population. Coasting tumbles, if modeled, are retained and counted.
Successful recovery deployment is assumed; inflation dynamics and canopy
strength are not established by this calculation.

## Reproduction

Use the pinned JAR, Java 17, NumPy, Matplotlib, Pillow, pdfLaTeX/Latin Modern,
and Poppler. Geography preparation additionally uses openlocationcode 1.0.1,
mgrs 1.7.1 and pyproj 3.8.0. The USGS map request and returned extent/hash are
cached in `inputs/far-launch/imagery/`; the image is USDA/USGS NAIP orthoimagery.
`inputs/far/` preserves the earlier plus-code reference cache, not used here.

```bash
python3 source/prepare_inputs.py
python3 source/export_atmosphere.py
python3 source/run_native_200.py
python3 source/postprocess.py
```

The independent native checks are archived under each scenario's `results/`.
They can be regenerated with `NativeRecovery` in `full` mode, using case IDs
1256 (parent median wind) and 1825 (parent maximum wind).

Completed worker batches are reused only when their input and engine hashes
match. `work/` is ignored scratch space. Final native states, events, landing
tables, statistics and validation receipts are preserved in the scenario
folders; global engine/validation receipts are under `results/`.
