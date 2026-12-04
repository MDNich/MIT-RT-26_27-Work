# Iris booster parachute dispersion at URRG

3 December 2026. **Final model: iteration 5**, pulled with its new motor exports at repository commit `18dd1c5c`.

[Six-slide Beamer PDF](docs/slides/iris-booster-dispersion.pdf) · [editable LaTeX](docs/slides/iris-booster-dispersion.tex) · [portable deck-source ZIP](docs/slides/iris-booster-dispersion_source.zip)

All figures use **Matplotlib PGF, real pdfLaTeX, `text.usetex=True`, and Latin Modern serif**. PNGs are rendered from the same PDF figures. The deck follows the Madrid/CERN-blue triangular-leading-edge presentation in MIT-RT-Simulation-Requests.

## Full-flight extension: apogees and landings relative to the launch pad

[Standalone slide 4 with URRG imagery](docs/slides/iris-booster-slide4-satellite.pdf) · [editable LaTeX](docs/slides/iris-booster-slide4-satellite.tex)

The original six-slide study below sampled **recovery from a prescribed 16,000 ft apogee**, with one calm native flight as a check. It did not simulate ascent for every wind case. The separate satellite slide adds **native OpenRocket flights from launch to booster ground hit**, using the same 2,000 wind profiles per regime (6,000 attempts), the source ORK recovery geometry, and each flight's actual apogee position, altitude, and velocity. The original deck is retained as the conditional 16,000 ft recovery comparison; its radii must not be substituted for the new pad-relative radii.

| Assumed mean 10 m wind | Completed / attempted | Median apogee offset from pad | Median landing radius | 95th-percentile landing radius |
|---|---:|---:|---:|---:|
| 5 mph | 1,914 / 2,000 | 146 m | 0.325 km | 0.695 km |
| 10 mph | 1,077 / 2,000 | 195 m | 0.447 km | 0.835 km |
| 15 mph | 586 / 2,000 | 206 m | 0.483 km | 0.849 km |

All position statistics in this table condition on completed native flights. The 10/15 mph groups' completed runs have only 6.09/6.44 mph mean surface winds: stronger-wind cases are preferentially missing. Their similar radii do not demonstrate a small effect of increasing wind. Bootstrap 95% sampling intervals for the conditional R95 estimates are 0.664--0.721, 0.814--0.849, and 0.811--0.865 km; these exclude model and wind-distribution uncertainty.

The full-flight calculation preserves the source's **1 m vertical launch guide**. Stronger wind cases can abort immediately after rail clearance with `Stage began to tumble under thrust`. Every attempted case is retained in `results/fullflight.csv`; incomplete flights have no fabricated landing coordinate. The slide's radii apply **only to completed flights with both booster recovery deployments and a ground-hit event**. A low radius among the remaining successful flights does not mean a high-wind regime is safer: the aborted cases are excluded. Confirm the effective launch-guide length before treating this as a prediction for the actual launch system.

**An engine abort is not a demonstrated physical failure or a measured failure probability.** The local `ModifiedEventSimulationEngine` still combines an instantaneous stall-margin check with `cg > cp` to trigger a tumble event, and aborts if thrust is present. That is the criterion implicated in [OpenRocket issue #3183](https://github.com/openrocket/openrocket/issues/3183); [upstream PR #3190](https://github.com/openrocket/openrocket/pull/3190) instead evaluates sustained angle of attack. The observed rail-exit aborts are consistent with this known limitation, but this study does not establish which aborted cases would recover physically. The full-flight map retains the archived MIT v6.6 engine and reports the missing outcomes explicitly. It cannot establish a 95% containment radius for all attempted flights.

Full-stack ascent is simulated through stage separation. Only the detached sustainer branch is then stopped, because it cannot influence the booster. The booster continues through coast, apogee, drogue, main, and landing in the native engine. Calm and nonzero-wind checks against the unpruned simulation give identical booster apogee and landing coordinates (`results/fullflight-branch-verification.json`). The calm booster apogee is 4,736.484 m AGL (15,539.6 ft), essentially above the vertical pad axis (a 0.00655 m numerical horizontal residual); that calm offset is **not** reused for the wind cases.

Native conditions are the stated URRG coordinates/elevation, ISA atmosphere, flat geodesy (no Coriolis acceleration), vertical guide, and random seed 12345. The source's disabled extra ensemble perturbations and absence of a flight-computer extension are retained. The prescribed altitude-dependent wind is supplied directly to the native engine and held fixed during each flight. Its shear reference remains 16,000 ft, so the same profile is used in both studies; the native flight is **not** forced to reach that altitude. Original wind inputs are paired by regime/case ID and checked exactly. Completion counts, apogee offsets, radius percentiles, and conditional bootstrap sampling intervals are in `results/fullflight-summary.json`.

The installed MIT engine uses a 0.0025 s non-FC RK4 step. Halving it to 0.00125 s in the calm and nonzero-wind verification cases changes the landing position by at most **0.0155 m**, apogee altitude by **0.209 m**, and flight time by **0.0353 s**. Recovery/event stepping stays native. These are two numerical checks, not a validation of aerodynamic coefficients or a convergence bound for every wind case. Reproduce them with `python3 source/verify_fullflight_native.py`; raw reference results are in `results/fullflight_checks/` and differences in `results/fullflight-step-verification.json`.

The map uses **USDA/USGS The National Map orthoimagery**, primarily aerial photography in a satellite-view presentation. The cached JPEG is exported directly in a WGS84 azimuthal-equidistant projection centered on the URRG pad. Native local east/north coordinates are overlaid in metres with the same origin; no Web Mercator pixel-to-metre approximation is used. The gold star marks the launch pad, red crosses mark completed flights' apogees, colored dots mark landings, and circles show the 50th/95th percentiles of **distance from the pad**. Flat ground at the launch elevation is retained: the photograph does not supply terrain interception or landing-surface elevation. The image request, returned extent, service metadata, and image hash are archived in `inputs/imagery/` and `results/satellite-map-provenance.json`.

Rebuild only the standalone slide from committed numerical results and cached imagery:

```bash
python3 source/plot_satellite_slide.py
cd docs/slides
latexmk -pdf -interaction=nonstopmode -halt-on-error iris-booster-slide4-satellite.tex
```

To rerun the full-flight ensemble from the study directory, use `python3 -u source/run_fullflight.py` (Java 17; default 2,000 cases per regime, six separate JVMs, source 1 m guide). `--rail-length METRES` changes the guide for an explicit alternate scenario and overwrites the final full-flight results on completion. `--count N` selects the first N archived draws per regime. `OR_JAR` can select the exact native engine artifact. Refreshing the imagery is optional: `python3 source/fetch_urrg_imagery.py --refresh` replays the saved geographic export request; without `--refresh`, the archived image is retained. Refreshing may return imagery from a newer service revision, so the cached image is the reproducible deliverable.

## Original conditional-recovery findings

The updated ORK has an **8.01 ft main**, a **46.68 in drogue**, and **29.417 kg booster burnout mass**. With the supplied main Cd = 1.6, the model gives **25.34 ft/s** main descent at URRG ground density, close to the user's 25 ft/s estimate. The stored drogue gives **92.54 ft/s**, compared with the estimated 100 ft/s.

At the requested **16,000 ft AGL** apogee, drogue deployment is immediate and main deployment is at **1,500 ft AGL**. Calm-wind descent takes **197.4 s** for ORK geometry, including **57.8 s under main**. The effective-drag model calibrated to 100/25 ft/s gives **188.1 s**, including **58.6 s under main**. Most of the roughly 9 s difference comes from the slower modeled drogue.

| Assumed mean wind at 10 m | ORK geometry median radius | ORK geometry 95th-percentile radius | 100/25 estimate 95th-percentile radius |
|---|---:|---:|---:|
| 5 mph | 0.51 km | 1.10 km | 1.04 km |
| 10 mph | 1.03 km | 2.21 km | 2.08 km |
| 15 mph | 1.54 km | 3.33 km | 3.14 km |

These are **distances from the apogee ground projection**, conditional on the assumed wind distributions, deployment success, and initial state. They are not measured URRG probabilities, pad-relative landing distances, or a launch-day forecast. Add the booster's actual apogee offset to locate the cloud geographically. Baseline initial horizontal velocity is zero.

## Source model and recovery settings

The source file is `simulation_work/generic/openrocket/OpenRocket2026/2627_official/20267.twostager.iteration5.ork`, introduced by commit `4953f250`. Exact motor exports were added by `18dd1c5c` under `OpenRocket2026/Motors/3/`. The source ORK and both motor files are archived, with hashes, in `inputs/`. The original design is unchanged.

Selected configuration: **Simulation 3**, `c8185fc3-f485-4d61-82c2-6ed53a72244c`.

| Motor | File | Exact OpenRocket digest |
|---|---|---|
| Booster O7453 | `booster_17_cdr.eng` | `066822f32352a554bc272a1a2ff5dc0e` |
| Sustainer N4519 | `sustainer_4_cdr.eng` | `86c6facdbe79d4108b94d1620fd3ea9c` |

Both current motors resolve and their digests are explicitly verified by the native harness. Missing motors in the unused older configuration are recorded as loader warnings.

**The selected configuration sets both booster parachutes to `NEVER`.** The requested successful-recovery study explicitly restores the component defaults: `Boost Drogue Parachute` at apogee with zero delay, and `Boost Main Parachute` descending through 457.2 m (1,500 ft) AGL. This is a study override, not a claim that the original selected configuration will deploy them.

| Input | Stored iteration-5 booster | Study setting |
|---|---|---|
| Drogue diameter / Cd | 46.68 in / 0.55 | Retained |
| Main diameter / Cd | 96.12 in (8.01 ft) / 1.6 | Retained |
| Main fabric density | 0.067 kg/m² | 1.1 oz/yd² = 0.03730 kg/m² |
| Main suspension | 12 lines, 8 ft each | 6 lines, 10 ft each |
| Line material | Elastic cord, 0.0018 kg/m | Retained; no replacement line material supplied |
| Parachute component mass overrides | Both zero | Retained |
| `Boost_Recovery` mass component | 2.018486 kg | Retained |

The fabric specification is interpreted as **oz/yd²**. Material, Cd, and suspension specifications are applied to the main; the source drogue is retained. The new model represents recovery mass through its existing mass budget: the two parachute components have explicit zero mass overrides, alongside `Boost_Recovery`. Consequently changing their fabric and line parameters does **not** change the source booster mass. This study preserves that budget and does not infer a new measured recovery mass from fabric alone. Inflation time, porosity corrections, strength, and opening loads cannot be determined from those material/line parameters.

Native OpenRocket gives **12.0927725842 kg** booster structure mass (including the source recovery budget). The O7453 export gives **17.324263 kg** spent motor mass (35.532564 kg total minus 18.208301 kg propellant). Their sum is **29.4170355842 kg**. Only booster stage 1 is included; sustainer mass is excluded. The main uses OR's circular reference area, pi D²/4; Cd is assumed to refer to that area.

Two cases are carried through the same wind realizations:

1. **`ork_geometry`**: source drogue CdA = 0.607270 m²; main CdA = 7.490397 m². Both remain deployed after main opening, as in native `BasicLandingStepper`; total post-main CdA = 8.097667 m². Constant recovery mass = 29.417036 kg.
2. **`target_100_25`**: effective `(CdA)/m = 2 g_ground / (rho_ground V_target²)`, calibrated to 100 ft/s under drogue and 25 ft/s under combined main+drogue at URRG ground density. The combined value already includes the drogue; it is not added twice. This is a rate-calibrated comparison, not a second physical canopy design. Speeds vary with density aloft.

At fixed mass and source drogue, 25 ft/s corresponds algebraically to an equivalent circular main diameter of about 8.13 ft at Cd 1.6. This comparison is not a final canopy selection or a substitute for measured Cd/descent performance.

## Site and equations

URRG: MGRS `18TUN2061530290`, latitude 42.70416776971639°, longitude -77.19029501648315°. Ground elevation **268.603118896 m MSL** is reused from the repository's USGS 3DEP point query, retrieved 11 October 2026: [elevation provenance](https://epqs.nationalmap.gov/v1/json?x=-77.19029501648315&y=42.70416776971639&units=Meters&wkid=4326&includeDate=False). Terrain away from the pad is not modeled.

The independent recovery solver starts at east/north/height `(0,0,4876.8)` m and zero velocity at apogee. The requested 16,000 ft is interpreted as AGL. Drogue drag is active immediately; main drag is added at the descending 457.2 m crossing. The drogue stays deployed. Ground is a flat plane at launch-site elevation.

In east/north/up coordinates:

`dr/dt = v`

`dv/dt = -g(h) zhat - [rho(h) sum(Cd A)/(2 m)] |v-w(h)| [v-w(h)]`

This matches the native OR recovery force law. ISA tropospheric density uses absolute height `h + elevation`:

`T = 288.15 - 0.0065 (h + elevation)`

`p = 101325 (T/288.15)^[9.80665/(287.053*0.0065)]`, `rho = p/(287.053 T)`.

Ground density is 1.193721 kg/m³. Gravity follows OR's WGS latitude and inverse-square altitude corrections with Earth radius 6,371,000 m. Integration uses RK4 at **0.05 s**. Drogue and main are separate integration segments, with interpolation to main and ground altitude crossings.

This is a **conditional recovery simulation**, not a native OpenRocket full-flight Monte Carlo. A separate native flight verifies mass and descent physics. Apogee position, velocity, and altitude are not jointly sampled from ascent. No terrain intersection, canopy inflation, pendulum motion, body lift, vertical wind, Coriolis acceleration, or recovery failure is modeled. Instantaneous drag changes are unsuitable for predicting peak opening loads.

## Wind distributions and seed

For each of 2,000 independent base realizations, NumPy PCG64 seed **20261203** draws these independent quantities, in order:

- Unit-mean Weibull speed multiplier: `weibull(shape=2) / Gamma(1.5)`.
- Meteorological wind **from** direction theta: uniform [0,2pi).
- Apogee speed multiplier G: uniform [1,2.5].
- Apogee direction turn delta: Normal(0,25°).

Speed is scaled to each regime's specified distribution mean: **5, 10, 15 mph** (1 mph = 0.44704 m/s). Distributions are illustrative and untruncated. Common base draws are reused across regimes/models for paired comparisons: **12,000 baseline trajectories**, not 12,000 independent weather measurements.

At height h AGL, `f = clip[(h-10)/(4876.8-10),0,1]`:

`speed(h) = V10 [1 + (G-1) f]`

`direction_from(h) = theta + delta f`

`wind_east = -speed sin(direction_from)`, `wind_north = -speed cos(direction_from)`.

Each profile is fixed in time, constant below 10 m, and capped above the apogee reference. There are no imposed gusts or vertical wind. **No URRG climatology fit or launch-day forecast is used.** Uniform direction avoids inventing a prevailing wind and makes the aggregate cloud approximately circular. Percentile circles are centered on the apogee ground projection. For flight-specific prediction, substitute a measured/forecast vertical profile; [NWS radiosonde observations](https://www.weather.gov/upperair/factsheet) describe the relevant measurement type, but no sounding data are used here.

## Sensitivity and verification

The main-altitude sweep uses 500, 1,000, 1,500, 2,000, and 3,000 ft AGL with the same 2,000 moderate-regime winds for each model. Results are in `results/main_altitude_sensitivity.csv`; all assume successful opening. This is not a deployment-altitude qualification.

An initial-horizontal-momentum check uses a fixed 10 mph wind from west, aloft gain 1.75, and no turn. Initial east velocities of -30, 0, +30 m/s give **0.998, 1.110, 1.262 km** eastward landing offsets. Ascent/apogee momentum uncertainty is much larger than numerical integration error.

Verification recorded in `results/verification.json`:

- 64 breezy cases per model at 0.05 versus 0.0125 s: maximum endpoint difference **0.726 mm**, maximum time difference **0.000046 s**.
- Constant-density terminal descent with exact wind entrainment: maximum absolute error below 1e-7; zero-wind zero drift, wind-from sign, rotational symmetry, finite results, and completed ground crossings pass.
- `AuditIris.java` runs the iteration-5 full flight in **OpenRocket MIT v6.6**, exact current motors, recovery enabled, requested main settings, calm ISA conditions at URRG, flat geodesy, and random seed 12345. Its booster apogee is about **15,540 ft AGL**, a separate validation case; the ensemble retains the user's prescribed **16,000 ft**.
- Independent/native recovery comparison starts at the native drogue event with its recorded state and switches main drag at the recorded native event height (about **452.4 m**, below the configured 457.2 m because of native event stepping). Agreement is about **0.019%** in drogue-to-ground time and **0.0014 m/s** in landing vertical speed. Baseline ensembles interpolate their main event to exactly 457.2 m.
- Native warnings are retained: supersonic body-model applicability, detached booster open forward airframe, and main deployment near 28.9 m/s. They do not demonstrate canopy/attachment survival. Only the two unused older motors fail to resolve; exact selected motor digests are checked.
- A 1,000-resample bootstrap, seed 20261204, gives a **2.13--2.28 km** 95% sampling interval for the moderate/ORK R95 estimate. This quantifies finite-sample variation only, excluding uncertainty in the wind distributions, mass, Cd, apogee state, density, and deployment behavior.

## Files and reproduction

- `inputs/`: exact iteration-5 ORK, current exported motor files, source hashes, and configuration audit.
- `source/AuditIris.java`: native mass/configuration audit and reference booster flight.
- `source/dispersion.py`: force model, all input draws, ensembles, sensitivity, and numerical checks.
- `source/plot_results.py`: PGF/LaTeX figures and generated slide macros.
- `results/ensemble.csv`: scenario/model/case, wind parameters, endpoint, phase times, and velocities. Bearings are radians; distances/velocities are SI.
- `results/nominal_*.csv`: calm trajectories, time measured from apogee.
- `results/native_booster.csv` and `native_comparison.csv`: native booster branch and independent descent comparison; time measured from launch.
- `results/summary.json`, `verification.json`, `engine.json`: unrounded results and software/JAR provenance.
- `figures/`: vector PDF, editable PGF, and PNG rendered from each PDF.
- `docs/slides/`: Beamer source, generated macros, PDF, portable source ZIP.
- `work/`: ignored logs/classes/QA renders; superseded iteration-4 working files are retained only here and are not published.

Requires Java 17; the MIT v6.6 JAR; Python packages in `source/requirements.txt`; pdfLaTeX/latexmk with Latin Modern and Beamer; Poppler `pdftoppm`. Exact versions and the JAR SHA-256 are in `results/engine.json`. SciPy is not required. From this study directory:

```bash
# Optional: override the default adjacent ActiveControl repository JAR path.
export OR_JAR=/path/to/OpenRocket-MIT-v6.6.jar
bash source/rerun.sh
```

The script verifies archived input hashes, reruns native OR, runs all ensembles/sensitivities/checks, makes PGF figures, builds the PDF, and packages the deck source ZIP. Ensure Java 17 `java`/`javac` are on PATH. A plots/deck-only rebuild uses the committed numerical results:

```bash
python3 source/plot_results.py
cd docs/slides
latexmk -pdf -interaction=nonstopmode -halt-on-error iris-booster-dispersion.tex
cd ../..
python3 source/package_deck.py
```

## References

- [NASA: Velocity During Recovery](https://www.grc.nasa.gov/www/k-12/VirtualAero/BottleRocket/airplane/rktvrecv.html): weight/drag balance and terminal-speed dependence. This study uses the supplied Cd, not the page's example coefficient.
- OpenRocket MIT v6.6 source: `BasicLandingStepper.java` (summed deployed CdA), `AbstractEulerStepper.java` (air-relative drag), `ExtendedISAModel.java`, `AtmosphericConditions.java`, `WGSGravityModel.java`, `MassCalculator.java`, and `Parachute.java`. Engine artifact SHA-256 is archived; no application source changes are made here.
- Template: `MIT-RT-Simulation-Requests/development_docs/openrocket/triangular-leading-edge-implementation/slides/triangular-leading-edge-slides_source.zip`, member `slides/triangular-leading-edge-summary.tex`. Madrid 16:9 with CERN blue `08357E`, light blue `8AAEE8`, green `38761D`, orange `FF7F0E`, red `7A0101`, gray `5B5B5B`; theme, block styling, and frame-number footer retained.
