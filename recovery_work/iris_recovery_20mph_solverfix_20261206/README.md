# Iris recovery dispersion: corrected full wind population

6 December 2026. Deliverables are the booster main-only and sustainer drogue/main
satellite dispersion PDFs under `figures/`. Distances on the plots are statute
miles; speeds are ft/s. Landing markers are opaque orange with dark outlines.
All figure text is typeset by real pdfLaTeX through Matplotlib's PGF backend,
using Latin Modern serif. PNG previews are rendered from the final PDFs.

[FAR map overlays](overlays/far/README.md) relocate these same offsets to the
user's plus-code center, **11S MV 26563 11845**. They change only the map and
labels; the simulations have not been rerun for FAR.

## Final results

Both stages include all 2,000 wind cases, with zero exclusions. All seven windy
pilots reproduce exactly in the full native batch.

| Stage | Landings | R50 from pad (miles) | R95 from pad (miles) | Median vertical touchdown (ft/s) |
|---|---:|---:|---:|---:|
| [Booster, main only](figures/iris-booster-dispersion-20mph.pdf) | 2,000 | 4.236 | 9.324 | 21.10 |
| [Sustainer, drogue/main](figures/iris-sustainer-dispersion-20mph.pdf) | 2,000 | 2.741 | 5.865 | 17.48 |

There are 570 native coasting-tumble sustainer trajectories in the population;
these are included and explicitly noted on its PDF. None of the booster
trajectories enters modeled tumbling. Successful deployment remains assumed.

## What changed

The previous study, `../iris_recovery_20mph_20261206`, aborted 1,647 of its 2,000
paired attempts at exactly 0.1725 seconds: the first step off the ORK's default
3.28 ft guide. Its instantaneous stall-plus-CP/CG check classified the guide-exit
crosswind transient as tumbling under thrust. The resulting 353-case maps had a
mean reference wind of only 9.64 ft/s and cannot represent the full requested
29.33 ft/s nominal population. Those old PDFs are superseded by this study.

The MIT engine now backports [upstream OpenRocket PR 3190](https://github.com/openrocket/openrocket/pull/3190),
commit `0fca9a998744b087ea935f1218b61078b06d016e`, addressing
[issue 3183](https://github.com/openrocket/openrocket/issues/3183).
Both standard and modified simulation engines use a filtered angle-of-attack
tumble detector. It requires sustained AOA above 60 degrees, with a time constant
of two pitch periods, bounded between 0.05 and 2 seconds. The detector is gated
while on the guide or below 1 Pa dynamic pressure. Branches inherit independent
copies of its history. Pitch response is calculated from aerodynamic restoring
stiffness and longitudinal inertia; it sets the detection time scale without
changing forces or integration. High-AOA warnings remain available. Sustained
instability still triggers tumbling and, when under thrust, an abort.

**The effective vertical launch guide is 20 ft (6.096 m), explicitly confirmed by
the user.** This replaces the source default in the study harness. The original
ORK snapshot remains unchanged; it contains no launch lugs that would reduce
this effective length. The corrected detector with the old 3.28 ft guide still
found sustained tumbling in the strongest pilot wind. That diagnostic is kept
in `results/pilot-guide-1m.jsonl`; it was not suppressed to force a successful run.

## Configuration

- Source: `20267.twostager.iteration5.ork`, Simulation 3, flight configuration
  `c8185fc3-f485-4d61-82c2-6ed53a72244c`. Source file and motor hashes are retained
  in `inputs/provenance.json`. O7453 booster and N4519 sustainer motor digests
  are checked at runtime. No custom flight computer is active.
- URRG launch: `18TUN2061530290`, 42.70416776971639 degrees N,
  77.19029501648315 degrees W. Ground elevation is 0.166902 miles MSL.
  Vertical guide, ISA atmosphere, flat geodesy and flat ground at pad elevation.
- Booster: no drogue; 10 ft main (0.001894 miles diameter), Cd 1.6, deploys at
  native booster apogee with zero configured delay. Six 10 ft lines. The source
  lumped mass budget is retained, with no mass credit for removing a drogue.
  Burned-out stage mass is 29.4170355842 kg internally.
- Sustainer: source 4 ft drogue (0.000758 miles diameter), Cd 0.55, at native
  apogee; source 8.24 ft main (0.001561 miles diameter), Cd 1.6, at 0.284091 miles
  AGL. Both remain deployed after the main opens. Burned-out mass is
  14.81986690615 kg internally. Materials, lines and mass overrides are retained.
- The specified canopies are used directly, without recalibration to a target
  descent speed. Calm vertical touchdown speeds are approximately 21.10 ft/s
  for the booster and 17.48 ft/s for the sustainer under these assumptions.

## Wind population

All 2,000 original paired draws are reused exactly. Their nominal reference
mean is 29.3333 ft/s (20 mph); the realized sample mean is **28.96047 ft/s**.
The reference height is 0.006214 miles AGL (10 m). Speeds follow the original
Weibull shape-2 draws, doubled from the preceding moderate-wind scenario;
PCG64 seed 20261203 is retained. Wind-from bearing is uniform over 360 degrees.
The speed factor aloft is uniform from 1 to 2.5, with normally distributed
direction turn of standard deviation 25 degrees. Speed and direction vary
linearly between the reference height and 3.030303 miles AGL, then remain
constant above that height. The strongest reference draw is 84.42 ft/s.

These are fixed profiles, with **no temporal turbulence, gusts or vertical wind**.
Direction, shear and strength differ between flights, not randomly between
time steps. This is an illustrative ensemble rather than a launch-day forecast.
The prescribed wind above the shear cap is especially consequential for the
high-flying sustainer.

## Full-flight method and numerical checks

Each of the 2,000 paired cases uses the corrected native engine for full-stack
launch, separation, both motor ignitions, coast and each stage's first recovery
deployment. Apogee height, horizontal position and velocity are simulated;
apogee is not placed over the launch pad and old landing points are not scaled.
The configured native time step is 0.05 seconds, but this fork's legacy no-FC
path overrides it with a fixed 0.0025-second ascent step (with event-boundary
adjustments). The study retains that effective step. `results/native-ascents.jsonl` records all 4,000 native branch
outcomes and event histories.

After first deployment, a vectorized RK4 continuation integrates position and
velocity through recovery to ground, starting from each exact native state.
It uses the same gravity, wind field, mass and sum of deployed CdA as native
OpenRocket's landing stepper. The sustainer's main is added at its specified
height, retaining the drogue. It includes horizontal inertia and drag, rather
than assuming instantaneous drift at wind speed. Recovery time step is 0.05 s,
with interpolation to the main-deployment and ground-height events.

Atmospheric temperature and pressure are interpolated from the native ISA
500 m grid, exported through 40 km MSL, and density is calculated from them.
This matches native OpenRocket through the stratosphere; a tropospheric-only
approximation is not used. Latitude-dependent gravity uses each trajectory's
northward displacement. Internal calculations use SI; exact international foot
and statute-mile conversions are applied only for display/export.

Eight pilot cases (calm, representative winds, maximum wind and maximum aloft
factor) also run **entirely in native OpenRocket to ground**, yielding 16
independent stage checks. Native and continuation ascent/apogee states match
exactly. Their largest landing difference is 0.00877 miles; recovery step halving
changes pilot landings by less than 0.000002 miles. Three paired native ascent
cases also run at half the **actual** ascent step, 0.00125 seconds, using
`NativeStepConvergence.java`; this changes the checked landing positions by
at most 0.01046 miles and apogee heights by less than 0.03 percent.
Changing only the requested setting to 0.025
seconds produces identical results and is archived as a separate diagnostic,
not treated as a convergence test. Machine-readable checks and
exact errors are in `results/validation.json`. Native events and recovery
continuation events are separately identified in `results/landing-results.jsonl`.

The plotted circles are empirical 50th and 95th percentiles of distance **from
the launch pad**, not confidence ellipses around the landing centroid. The
figures use a common map scale and include all landing and apogee positions.
`results/summary.json` gives the results, population counts and any native
coasting-tumble events. A coasting tumble is preserved as a native modeled
trajectory; it is not filtered out because it has a different apogee.

Successful canopy deployment is assumed. Inflation dynamics, canopy strength,
terrain interception, access and a measured forecast are not established by
this calculation. The far-tail ascent can also leave the low-AOA aerodynamic
model's reliable range; retaining those draws removes the previous selection
bias, without validating high-AOA aerodynamics.

## Files and reproduction

`inputs/` archives the unchanged rocket, motors, wind cases, native atmosphere
and georeferenced imagery. `results/` contains all native/continued trajectories,
pilot and convergence checks, imperial landing tables and summary/validation
receipts. `figures/` contains the two PDFs, PGF sources and PDF-rendered previews.
`work/` is ignored scratch space for worker batches and baseline engine checks.

The satellite-view backdrop is public USDA/USGS The National Map NAIP
orthoimagery, primarily aerial photography, projected to WGS84 azimuthal
equidistant coordinates centered on the URRG pad. The export request, returned
extent and image SHA-256 are archived under `inputs/imagery/`. It is cached for
reproducibility, not generated artwork or a current satellite acquisition.

With Java 17, NumPy, Matplotlib, Pillow, pdfLaTeX/Latin Modern and Poppler:

```bash
export OR_JAR=/path/to/the/archived-engine/OpenRocket-MIT-v6.6.jar
python3 source/run_native.py
python3 source/recovery.py
python3 source/plot_dispersion.py
python3 source/validate.py
```

The runner enforces the archived engine/input hashes and reuses only completed
matching worker batches. Pilot and atmosphere regeneration commands are in
`source/reproduce_checks.sh`. The installed application is not replaced by
this study. Corrected engine source is commit `64d83661734c0f356661f85c7b24cee562e9466f`
in `MDNich/ActiveControl_MIT_RktTeam`, pushed to GitHub. The tested JAR SHA-256 is
`17ecb4e2b85839dbcc31e6714b1c2caa61cf9f4426f8dc6d6a0a9f00e5836427`.
The 30 targeted regressions pass. The full core suite has 13 failures whose
names and messages exactly match the unmodified baseline (material database,
mass fixtures and locale formatting); its 12 additional tumble tests pass.
`results/solver-test-summary.json` and `results/baseline-test-summary.json`
preserve those results; `results/solver-fix.patch` archives the applied change.
