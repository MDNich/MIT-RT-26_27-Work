# Iris CFRP case: issue 13

Study requested on 3 December 2026: [CFRP case FEA](https://github.com/MDNich/MIT-RT-Simulation-Requests/issues/13). Start with the booster using ANSYS Composite PrepPost (ACP), structural analysis and transient thermal analysis. All durable study work belongs here. The former Iris and power-board campaigns remain closed.

**Status: first-run screening in progress. The user authorized identical final properties for the two cure schedules. ACP layups are built and the two-pass pressure case has solved; a validated minimum layer count or firing lifetime has not been established.**

[First-run assumptions](configs/first_run_assumptions.json) separate supplied dimensions from estimated lamina constants, surrogate cohesive laws, an idealized bonded sleeve and a normalized thermal pulse. These are screening inputs, not measured failure allowables.

The initial audit PDF predates the later user thickness and cure-hold clarifications recorded below; its native verification results remain applicable. Read the [LaTeX input audit and workflow verification](docs/input-audit.pdf) ([editable source](docs/input-audit.tex)). ACP successfully imported and saved the booster reference mesh with explicit MKS units. Native MAPDL steady conduction agrees with an analytical benchmark; this uses synthetic properties and is not a firing simulation. [Audited records](validation/native_preflight.json) distinguish these checks from design results.

## Confirmed inputs

- Booster case length 48 in (1219.2 mm), composite ID 5.625 in (142.875 mm), operating pressure 850 psi (about 5.86 MPa), winding directions plus/minus 54.73 degrees from the axis, fibre volume fraction 0.66.
- User clarification: one layer means a single end-to-end winding pass without carbon fibre overlapping itself, with cured thickness 0.1515 in (about 3.85 mm). This supersedes the issue's forward/back-pair terminology. Two such passes sum nominally to about 7.70 mm; coverage and interweaving still need an explicit modelling approximation.
- Potted length is 0.35 times 5.625 in, about 50 mm. Candidate cure holds are 80 C for 1 hour and 55 C for 2 hours; ramps and cooling are unspecified.
- User-supplied STEP files are archived byte-for-byte in `inputs/geometry`. OpenCASCADE import verifies one annular solid per file. The booster liner has ID 130.175 mm, OD 142.875 mm and thickness 6.35 mm. Neither file includes aluminium hardware or a CFRP wall.
- The two issue datasheets are archived in `inputs/sources`. Toray's composite test values use #2592 resin, not MAX HTE. MAX HTE's published shear strengths are test results, not calibrated interface cohesive laws.

## Inputs needed for the design result

1. Winding coverage/interweaving, manufacturing/void assumptions and final properties corresponding to the candidate cure schedules.
2. Aluminium end-fitting geometry, alloy, location of the supplied potted length, bondline thickness, surface preparation, pressure seal diameter and axial load path. These determine the debonding stress field.
3. Pressure/time and wall-heating/exposure history, initial temperature, external cooling and liner/interface thermal properties. Previous Iris thermal histories are exploratory and are not silently reused.
4. Temperature-dependent laminate properties and separate traction/separation or fracture data for ply/ply, CF/epoxy and epoxy/aluminium interfaces. Missing data may support explicitly labelled screening assumptions, but not a validated minimum layer count.
5. Required design/proof factor and acceptance definition (damage initiation versus pressure containment).

See `configs/study_scope.json` for supplied values and unresolved fields. Single-pass thickness, potted length and candidate cure holds are recorded from the user. End-fitting/bond geometry and heating history remain outstanding.

## Intended analysis and acceptance

ACP uses the final cured lamina material properties; modelling the cure process is not a prerequisite for the structural study. Predicting differences between the two cure schedules requires corresponding final-property data, or a resin-calibrated ACCS cure workflow. ACCS installation and licensing have not been verified.

ACP defines the balanced helical layup and local fibre directions, then exports a layered solid/interface model for structural solving. A separate thermal model supplies the temperature history to the structural model. Interlaminar failure and the two distinct hardware-bond failure locations are tracked separately. An intact cylindrical membrane check verifies the load path; it cannot establish delamination or end-fitting debonding.

Validate native runtime and ACP export first. Then check geometry, equilibrium, energy balance, fibre orientations, through-thickness temperature transfer, mesh and increment convergence before interpreting damage. Preserve failed runs and distinguish numerical nonconvergence, material-range limits, damage initiation and loss of pressure containment. Do not select a production layer count from uncalibrated cohesive parameters.

## Reproduction

`model/audit_geometry.py` requires Gmsh/OpenCASCADE (tested with Gmsh 4.15.2):

```bash
python model/audit_geometry.py
```

`model/guest_command.py` accepts PowerShell on stdin and targets the existing `Windows 11 (1)` ANSYS VM. It does not launch a solver by itself. A timeout requires process reconciliation before retrying.

Native launch details and current process state belong in `OPERATIONS.md`; receipts and retained result extracts belong in `validation` and `runs`. Local transient files are ignored under `.runtime`. Reports will retain editable LaTeX and compile to PDF; plots will use Matplotlib's PGF/pdfLaTeX backend. Only scoped, checked milestones are committed and pushed to `main`.

To recheck the retained native results and rebuild the input audit:

```bash
python3 model/audit_preflight.py
PATH=/Library/TeX/texbin:$PATH python3 model/make_input_figures.py
cd docs
pdflatex -interaction=nonstopmode -halt-on-error input-audit.tex
pdflatex -interaction=nonstopmode -halt-on-error input-audit.tex
```

The current native ACP file is `runs/acp_probe_004/booster_reference.acph5`; keep its sibling `booster_reference.cdb` beside it. It contains a reference surface and axial rosette, **not a design laminate**. The native launchers use immutable run IDs and refuse an existing run folder or an already active native process. Before any rerun, read the operations record; these are completed verification jobs, not a queued production campaign.
