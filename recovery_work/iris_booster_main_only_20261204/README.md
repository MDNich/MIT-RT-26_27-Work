# Iris booster: main-only recovery at URRG

4 December 2026. Requested case: **no drogue, 10 ft main, Cd = 1.6, main at apogee**. The user confirmed Cd = 1.6 for this study. The 25 ft/s target is interpreted as vertical descent speed near URRG ground level.

[Six-slide Beamer PDF](docs/slides/iris-booster-main-only.pdf) · [editable LaTeX](docs/slides/iris-booster-main-only.tex) · [portable source ZIP](docs/slides/iris-booster-main-only_source.zip)

**Every spatial dispersion figure has a georeferenced URRG satellite-view background, and every coordinate/radius is relative to the launch pad.** Apogee positions and horizontal momentum come from native full-flight calculations. All Python figures use Matplotlib PGF, real pdfLaTeX, `text.usetex=True`, and Latin Modern serif; PNGs are rendered from those PDF figures. The deck follows the established Madrid/CERN-blue RT template.

## Result and design implication

At the retained **29.417 kg** booster recovery mass, a **10 ft, Cd = 1.6** main predicts **21.1 ft/s vertical touchdown speed**, slower than the requested 25 ft/s. Calm descent from the simulated apogee takes about **10.94 minutes**, compared with **3.22 minutes** for the previous drogue/main sequence. A main deployed at apogee substantially increases the time exposed to wind.

For reference, the circular diameter that gives exactly 25 ft/s in the terminal-speed equation at the same mass, Cd and URRG ground density is **8.44 ft**. This second case is a sizing sensitivity, not an alteration of the requested 10 ft canopy and not a manufacturer-qualified parachute selection.

| Assumed mean wind at 10 m above ground | Usable native ascents / attempts | Drogue/main R95 | 10 ft main-only R50 / R95 | 25 ft/s sizing-reference R95 |
|---|---:|---:|---:|---:|
| 5 mph | 1,914 / 2,000 | 0.695 km | 1.618 / 3.276 km | 2.726 km |
| 10 mph | 1,077 / 2,000 | 0.835 km | 2.196 / 3.853 km | 3.212 km |
| 15 mph | 586 / 2,000 | 0.849 km | 2.346 / 3.910 km | 3.263 km |

R50/R95 are percentiles of horizontal distance from the launch pad, **conditional on usable source ascents and successful canopy deployment**. They are not all-attempt containment boundaries. At the nominal 10 mph mean, the requested main-only case has about **4.6 times** the baseline R95. Even the 25 ft/s sizing reference has about **3.8 times** the baseline R95, so the deployment at apogee drives most of the drift increase; the larger 10 ft canopy increases it further.

The model supports main-only recovery as an idealized descent concept, with a slower vertical landing and a much larger retrieval area. It **does not verify reliable extraction/inflation, opening-load margins, attachment/airframe strength, landing damage, or physical failure probabilities**. These require the actual packed system, replacement mass, deployment/inflation evidence, and suitable structural/field tests. Apogee is a vertical turning point, not necessarily zero air-relative speed. Terrain and land access also determine whether a modeled landing is recoverable.

## Why the population is conditional

This study uses the same paired wind cases as the 3 December full-flight study: 6,000 original attempts, of which 3,577 completed ascent/recovery and 2,423 aborted during ascent. The installed MIT engine retains the instantaneous rod-exit tumble criterion associated with [OpenRocket issue #3183](https://github.com/openrocket/openrocket/issues/3183). An abort is a missing model outcome, not a measured physical failure probability. The source guide is 1 m and vertical; its effective length has not been replaced with a guessed launch-system value.

Stronger winds are preferentially absent from the usable cohort. In the nominal 10/15 mph groups, completed source cases have only about 6.09/6.44 mph mean wind at 10 m. Therefore the similar R95 values for those two groups do not demonstrate that stronger winds have little effect. The maps support a paired comparison between recovery arrangements. Resolving ascent-model limitations, confirming launch guidance, and using a launch-day wind profile are necessary for a flight-specific footprint.

`results/ensemble.csv` retains all 6,000 original IDs for each of the three designs (18,000 rows). Missing ascents are marked `ascent_incomplete`, with NaN landing coordinates; no synthetic landing or apogee is assigned to them. Of these rows, 7,154 are newly integrated main-only recoveries, 3,577 are the original native drogue/main endpoints, and the remainder are missing-outcome records.

## Rocket and recovery inputs

The latest model remains `simulation_work/generic/openrocket/OpenRocket2026/2627_official/20267.twostager.iteration5.ork`. It and its exact motor exports were introduced by source commits `4953f250` and `18dd1c5c`. The repository was fetched again on 4 December; subsequent remote updates did not change the rocket or recovery inputs. The prior ascent study is commit `d0ce214c`, `recovery_work/iris_booster_dispersion_20261203/`.

- Selected configuration: Simulation 3, `c8185fc3-f485-4d61-82c2-6ed53a72244c`.
- Booster: O7453, `booster_17_cdr.eng`, digest `066822f32352a554bc272a1a2ff5dc0e`.
- Sustainer: N4519, `sustainer_4_cdr.eng`, digest `86c6facdbe79d4108b94d1620fd3ea9c`.
- Booster burnout/recovery mass: 29.4170355842 kg. Source structure and spent motor masses are unchanged.
- Requested main: diameter 3.048 m, Cd 1.6, circular reference area 7.296588 m², CdA 11.674540 m²; apogee event with zero configured delay.
- Drogue: disabled (`NEVER`), with no deployed drag in either new case. The source zero-mass bookkeeping component is retained so topology and the lumped mass budget remain unchanged.
- Main fabric/lines: inherited 1.1 oz/yd² ripstop nylon, six lines of 10 ft. These do not establish inflation or opening strength. Both source parachute components have zero mass overrides; the existing 2.018486 kg `Boost_Recovery` mass component is retained. A removal/resize mass change cannot be inferred from that lumped budget without new hardware data.
- Baseline: 46.68 in, Cd 0.55 drogue at apogee; 8.01 ft, Cd 1.6 main at 1,500 ft AGL, both retained after main deployment. The baseline restores these source component events because the selected source flight configuration originally set them to `NEVER`.
- The 25 ft/s reference uses diameter 2.573292855 m (8.44256 ft), Cd 1.6, no drogue, apogee deployment. Its diameter is derived from the terminal-speed equation, not independently validated.

The 10 ft diameter is interpreted using OpenRocket's circular reference-area convention. A canopy manufacturer's nominal/flat diameter and drag coefficient must use compatible area definitions. The original ORK is archived unchanged; the fresh native harness applies the study overrides in memory.

## Full-flight coupling and equations

The packed mass and ascent aerodynamics do not change under these overrides. Each completed source flight supplies its own launch-relative apogee east/north position, altitude, and horizontal velocity. Recovery starts at the native maximum-altitude sample, setting vertical velocity to zero at the physical turning point. This small event approximation is checked against fresh native full flights, which use OpenRocket's own apogee-event detection and main deployment timing. The apogee offset is not assumed to be zero or replaced by one calm-wind offset.

The native calm reference reaches about **15,540 ft AGL**, rather than being forced to the earlier nominal 16,000 ft. Other flights retain their individually computed apogees. Wind shear uses the same 16,000 ft reference height as the previous study so the weather cases remain paired.

For east/north/up position r, ground velocity v and actual wind velocity w(h):

`dr/dt = v`

`dv/dt = -g(h) zhat - [rho(h) Cd A/(2m)] |v-w(h)| [v-w(h)]`.

The main-only drag area is active from apogee to ground. The baseline comparison retains the archived native endpoints; a separate recovery continuation reproduces them to within 2.65 m despite different altitude-event stepping at the baseline main trigger. No canopy inflation, pendulum motion, vertical wind or terrain interception is included.

URRG launch: MGRS `18TUN2061530290`, latitude 42.70416776971639°, longitude -77.19029501648315°, ground 268.603118896 m MSL. Native runs use ISA atmosphere, flat geodesy (no Coriolis), a vertical 1 m guide, and random seed 12345; no FC or extra ensemble perturbations are enabled. Ground is a flat plane at the pad elevation.

ISA tropospheric density is evaluated at h + ground elevation. Gravity uses the WGS latitude expression and inverse-square altitude correction, matching the previous verified recovery solver. The terminal-speed sizing relation is `Vt = sqrt(2mg/(rho Cd A))`, with ground density 1.193721 kg/m³ and gravity 9.803297 m/s². These are **vertical** terminal rates; horizontal wind drift remains part of the motion.

Recovery is integrated by RK4 at 0.05 s, with interpolation to ground. Each profile is fixed in time. Original NumPy PCG64 seed 20261203 generated 2,000 common base draws reused across the three regimes:

- Wind speed at 10 m (33 ft) above ground: Weibull shape 2, scaled to means 5, 10 and 15 mph.
- Meteorological wind-from bearing: uniform 0--360°.
- Aloft speed factor: uniform 1--2.5.
- Aloft direction turn: Normal(0,25°).

For `f = clip[(h-10)/(4876.8-10),0,1]`, speed is `V10[1+(G-1)f]`, direction is `theta + turn*f`, and actual east/north wind is `-speed*(sin(direction),cos(direction))`. Native OpenRocket adds its wind vector to ground velocity, so the Java listener supplies the opposite-sign, meteorological-from vector. These are assumed scenarios, not a measured URRG climatology or forecast.

## Verification and precision

- **42 fresh native full-flight checks**: 38 completed flights and four controls that reproduce source ascent aborts. Selection covers calm, endpoint extrema/median, aloft-gain and direction-turn extrema in every wind group, for both new canopy sizes.
- All 38 completed native checks deploy **exactly one main**, and the apogee fields match the archived source ascent to within 4.4e-9 in stored SI field values. The source mass and selected motor digests are explicitly checked.
- The coupled recovery model agrees with those native landing endpoints within **0.822 m**, flight times within **0.044 s**, and vertical landing speed within **0.00138 m/s**. This is numerical agreement, not a claim of field accuracy.
- For 16 initial states per main-only design, 0.05 versus 0.0125 s changes landing position by at most **3.6 micrometres** and time by 0.43 microseconds. Constant-density terminal descent with wind entrainment agrees with its analytic solution to below 1e-7.
- Repeating the original two-chute recovery from all 3,577 archived apogees gives a maximum endpoint difference of **2.641 m**, with a 95th-percentile difference of **1.221 m**. The main-at-1,500 ft event is interpolated in the recovery solver and discretely stepped in native OR; actual native baseline endpoints are used in the comparison.
- All 7,154 new recovery integrations reach the flat ground plane. Bootstrap intervals use 1,000 resamples, PCG64 seed 20261204, within each completed cohort. They measure finite-sample variation only, excluding model, mass, Cd, deployment and weather-distribution uncertainty.

Raw validation outputs and full calm flight traces are retained under `results/native/`; summary checks are in `results/verification.json` and `results/native-validation.json`. Input/source hashes are in `inputs/study-provenance.json`, `inputs/provenance.json`, and the archived engine metadata. The engine JAR SHA-256 is `6f62f0685259e9695586cf0b19e7872703f0b6db08bdfcb384a0e6224f848088`.

## Satellite maps and files

The satellite-view basemap is [USDA/USGS The National Map orthoimagery](https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer?f=pjson), primarily NAIP aerial photography. The service describes a June 2024 refresh; retrieval on 4 December 2026 does not imply the photos were acquired in 2026. Exact request, service metadata, returned projected extent and image hash are archived. A 3,000 × 3,000 pixel export covers ±6 km in a WGS84 azimuthal-equidistant projection centred on the pad. Both spatial figures show ±5 km, and every plotted endpoint/apogee is inside the frame. No Web Mercator scale approximation or generated imagery is used. The imagery does not provide terrain interception or property boundaries.

- `docs/slides/`: new six-slide PDF, LaTeX, generated result macros, portable source ZIP.
- `figures/descent_comparison.*`: native calm full-flight and descent-speed curves.
- `figures/main10_footprints.*`: 10 ft main-only footprints for all three wind regimes, relative to launch.
- `figures/paired_footprints.*`: same-cohort drogue/main, 10 ft main-only, and 25 ft/s sizing-reference footprints; common scale and satellite background.
- `inputs/`: unchanged ORK, exact motors, hash manifests, cached imagery, and self-contained snapshots of the source ascent data/audit.
- `results/ensemble.csv`: three designs × 6,000 source IDs, including explicit missing outcomes; SI units.
- `results/summary.json`: conditional percentiles, bootstrap intervals, and recovery-only nominal integration values. Slide descent curves and displayed calm durations use the fresh/archived **native full-flight traces**.
- `source/`: recovery equations, analysis, fresh native Java validation, plotting, imagery retrieval, packaging, and rerun script.
- `work/`: ignored logs, compiled classes, and PDF QA renders.

## Reproduction

Requires Java 17; the exact MIT v6.6 JAR; Python dependencies in `source/requirements.txt`; pdfLaTeX/latexmk, Beamer and Latin Modern; Poppler `pdftoppm`. The input snapshots make the calculation independent of later changes elsewhere in the repository. From this folder:

```bash
export OR_JAR=/path/to/OpenRocket-MIT-v6.6.jar
bash source/rerun.sh
```

This reuses the archived native ascent states, reruns all main-only recoveries and numerical checks, performs the 42 fresh native full flights, then rebuilds the figures, deck and source ZIP. It does not rerun the original 6,000 native ascents; their original harness is in the 3 December study. A figure/deck-only rebuild uses committed results:

```bash
python3 source/plot_results.py
cd docs/slides
latexmk -pdf -interaction=nonstopmode -halt-on-error iris-booster-main-only.tex
cd ../..
python3 source/package_deck.py
```

The cached basemap is used without network access. `python3 source/fetch_urrg_imagery.py --refresh` deliberately queries the service again and may change the image if its data revision has changed.

## References

- [NASA Glenn: Flight Equations with Drag](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/flight-equations-with-drag/): vector-force/terminal-speed basis; this study uses the user-confirmed Cd, not an inferred canopy rating.
- OpenRocket MIT v6.6: `BasicLandingStepper`, `AbstractEulerStepper`, `ExtendedISAModel`, `WGSGravityModel`, `Parachute`, `MassCalculator`, and `ModifiedEventSimulationEngine` in the archived engine.
- [OpenRocket issue #3183](https://github.com/openrocket/openrocket/issues/3183): why instantaneous rod-exit tumble aborts are model limitations rather than established physical failure probabilities.
- USDA / USGS The National Map: cached, geographically projected orthoimagery.
- RT triangular-leading-edge presentation template: Madrid 16:9, CERN blue `08357E`, light blue `8AAEE8`, green `38761D`, orange `FF7F0E`, red `7A0101`, Latin Modern.
