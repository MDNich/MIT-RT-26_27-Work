ITERATION 4 SUSTAINER VELOCITY STUDY
19 November 2026

Source: 20267.twostager.iteration4.ork, Project Iris Iteration 4 (Pre-CDR).
Selected source configuration: Simulation 4, f16f576f-50e8-49de-90cd-078b40e61618.
Engine: native OpenRocket MIT v6.6. All four flights completed to ground hit.
The original design file is unchanged. Input hashes are in manifest.json.

FILES
results/wind_00_fts_parachute_off.csv
results/wind_00_fts_parachute_on.csv
results/wind_30_fts_parachute_off.csv
results/wind_30_fts_parachute_on.csv
  Four requested time series, following the sustainer from launch to impact.
results/all_four_cases.csv
  The same samples combined, with case, wind, and parachute indicator columns.
results/summary.csv
  Principal results in feet, seconds, and ft/s.
results/events.csv
  Staging, ignition, deployment, ground-hit, and warning events for both branches.
results/*.ork
  Four saved native simulations, including both sustainer and booster branches.
  Custom motor files needed for reruns are included under inputs/.
plots/sustainer_velocity_profiles.{pdf,png,pgf}
  Total, lateral, and vertical profiles for all four cases.
plots/lateral_velocity_30fts.{pdf,png,pgf}
  Full-flight and early-flight views of lateral speed at 30 ft/s wind.
results/verification.json, logs/, source/
  Numerical checks, execution records, and rerun/plotting tools.

CSV DEFINITIONS
time_s: time since booster ignition, not since stage separation.
total_velocity: sqrt(vEast^2 + vNorth^2 + vUp^2), ground-relative speed.
lateral_velocity: sqrt(vEast^2 + vNorth^2), horizontal speed (nonnegative).
vertical_velocity: signed upward velocity; negative during descent.
The three requested velocities are provided in both m/s and ft/s.
Additional columns give signed east/north velocity in m/s, altitude AGL,
east/north position in meters, and mass in kilograms.
Conversion: 1 ft = 0.3048 m exactly.

All native samples are retained. There is no interpolation or smoothing.
The native integrator uses different time steps in free flight and recovery;
use time_s rather than assuming a fixed sampling rate. Coincident event
samples, if present, are retained. Each series ends at native ground hit;
it is not padded with zero velocity afterward. The last no-parachute sample
is at most 0.79 m below the launch plane because of native impact detection.

CONFIGURATION
O5559 booster (MITRT_Iris_1a) and N3842 sustainer (MITRT_Iris_1).
Both motor files were verified against the exact digests in the source ORK.
Booster burnout: 7.21 s; separation: 12.21 s;
sustainer ignition: 15.21 s; sustainer burnout: 18.63 s.
Vertical 1 m launch guide, source launch coordinates 28.61 N / 80.6 W,
sea-level launch altitude, ISA atmosphere, spherical Earth including Coriolis.
Source default Extended Barrowman aerodynamics; finite-wing option disabled.
No flight-computer extension or ensemble perturbation is enabled.

Wind cases: exactly 0 or 30 ft/s (0 or 9.144 m/s), constant with altitude
and time, no turbulence. Wind is from east, blowing west. OpenRocket's
pi/2-radian wind-model direction uses a +East vector that the aerodynamic
solver ADDS to ground velocity to obtain air-relative velocity.
The 30 ft/s condition is the requested high-wind sensitivity case, not a
global worst-case bound over gusts, shear, direction, launch tilt, or failures.

Parachute ON enables the existing sustainer recovery components:
  S_Drogue: 36 in diameter, Cd 0.5, apogee event + 1.5 s.
  S_MainParachute: 96 in diameter, Cd 1.5, descending through 1500 ft AGL.
Parachute OFF disables deployment of both, retaining their physical mass.
The source configuration's disabled booster recovery is retained in all cases.
The full stack flies until separation; the CSV then continues with the
sustainer only. The detached booster's motion is not mixed into the CSV.

RESULTS
No wind, no chutes: landing 134.82 s; total impact speed 1046.59 ft/s.
No wind, chutes: landing 417.61 s; total landing speed 25.41 ft/s.
30 ft/s wind, no chutes: landing 131.47 s; total impact speed 1043.13 ft/s.
30 ft/s wind, chutes: landing 414.39 s; total landing speed 39.31 ft/s,
  comprising lateral speed 30.00 ft/s and vertical velocity -25.41 ft/s.
With 30 ft/s wind, peak lateral speed is 299.34 ft/s at 18.415 s in both
recovery cases, before parachute deployment. Wind speed does not cap powered
lateral rocket motion. Under recovery, the horizontal motion reverses and
approaches westward wind drift; signed components are in the CSV.
No-wind cases need not have identically zero horizontal velocity: the source
spherical-Earth simulation retains Coriolis and native attitude dynamics.

MODEL WARNINGS AND LIMITS
Native OpenRocket warns that body calculations may be inaccurate at
supersonic speeds. In both recovery cases it also flags main deployment at
37.5 m/s (approximately 123 ft/s). The model assumes successful deployment;
it does not assess canopy or attachment survival under that opening load.
The detached booster has an open-forward-airframe warning for B_Boattail.
Complete warnings and their times are preserved in results/events.csv.
No simulation abort or tumble event occurred. No-parachute descent uses the
native intact-vehicle aerodynamic model; breakup is not modeled.

VERIFICATION AND PLOTS
Checks passed: finite velocity data, chronological time, expected staging and
deployment events, ground-hit completion, equal mass in corresponding cases,
identical trajectories before first deployment for each wind pair, exact input
hash preservation, and total/lateral speed consistency with vector components.
The four saved ORKs were independently checked for the intended wind and
recovery settings.
All plot text is typeset with real pdfLaTeX using Matplotlib's PGF backend,
text.usetex=True, and the project's Latin Modern fonts. PNGs were rasterized
from those same PDF figures; the final images were visually inspected.

RERUN
source/rerun.sh runs the native simulations and regenerates the CSVs and plots.
OR_JAR and OR_JAVA_DIR can override the recorded local engine/runtime paths.
Use the engine checksum in manifest.json for exact version provenance.
Requirements: Java 17, Python with NumPy/Pandas/Matplotlib, pdfLaTeX with
Latin Modern, and Poppler pdftoppm. Rerunning replaces this study's outputs.
