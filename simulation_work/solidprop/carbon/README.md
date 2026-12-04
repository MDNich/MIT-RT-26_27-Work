# Iris CFRP case: issue 13

Study requested on 3 December 2026: [CFRP case FEA](https://github.com/MDNich/MIT-RT-Simulation-Requests/issues/13). Start with the booster using ANSYS Composite PrepPost (ACP), structural analysis and transient thermal analysis. All durable study work belongs here. The former Iris and power-board campaigns remain closed.

**Status: the bounded first run is complete. Native ACP/MAPDL pressure, local interface-damage and transient thermal results have been audited. Both cure schedules use identical final properties, as requested. A qualified minimum pass count or burst pressure has not been established.**

**4 December update:** the user clarified hollow aluminium rings at both ends, each with a lip epoxied to the cut end face, and requested **5 and 10 thou adhesive (0.127 and 0.254 mm)**. The [revised fitting specification](configs/ring_lip_revision_20261204.json) records these inputs. The two supplied SolidWorks parts are now copied from repository `tmp`, exported natively, and audited in [the CAD record](validation/ring_cad_audit_20261204.json). The nozzle carrier land is 5.625 in OD; the forward ring main cylinder is 5.800 in OD and cannot fit the specified 5.625 in case ID without an assembly change. A fit clarification is pending. The published deck below describes the former sleeve-only first run; it does not include the newly specified lip.

[Six-slide RT-template Beamer deck](docs/first-run-slides.pdf) · [editable LaTeX](docs/first-run-slides.tex) · [source bundle](docs/first-run-slides-source.zip) · [build instructions](docs/BUILD.md) · [numerical audit](validation/first_run_results.json).

At 850 psi, predicted mid-length radial expansion is about **0.083 / 0.021 / 0.013 mm** for **2 / 4 / 6 single passes**. The idealized two-pass joint develops assumed-law damage at about **790–840 psi equivalent axial load for CF/epoxy** and **480–600 psi for epoxy/aluminium**; the ply/ply model shows no damage through its applied load of about **1330 psi equivalent**. These are separate unit-width joint models, not measured failure pressures. The aluminium-interface onset changes by **20%** with mesh refinement and is not mesh converged; post-damage numerical termination is not burst.

An illustrative 100 K, 10 s solid-bore-temperature pulse produces a **3.5 K** peak rise at the liner/CFRP interface after about **43 s**. Native and independent thermal peaks differ by about **0.5%**. This is not a firing or cure simulation, and the thermal field was not applied to the joint. The first-run decision is to characterize the actual bond and fitting before selecting a minimum winding count.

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
2. Aluminium ring/lip dimensions, alloy, location of the supplied potted length, application of the specified 5/10-thou bondlines, surface preparation, pressure seal diameter and axial load path. These determine the debonding stress field.
3. Pressure/time and wall-heating/exposure history, initial temperature, external cooling and liner/interface thermal properties. Previous Iris thermal histories are exploratory and are not silently reused.
4. Temperature-dependent laminate properties and separate traction/separation or fracture data for ply/ply, CF/epoxy and epoxy/aluminium interfaces. Missing data may support explicitly labelled screening assumptions, but not a validated minimum layer count.
5. Required design/proof factor and acceptance definition (damage initiation versus pressure containment).

See `configs/study_scope.json` for supplied values and unresolved fields. Single-pass thickness, potted length and candidate cure holds are recorded from the user. End-fitting/bond geometry and heating history remain outstanding.

## Implemented first-run analysis and limits

ACP uses the final cured lamina material properties; modelling the cure process is not a prerequisite for the structural study. Predicting differences between the two cure schedules requires corresponding final-property data, or a resin-calibrated ACCS cure workflow. ACCS installation and licensing have not been verified.

ACP defines alternating +/-54.73 degree ideal plies and exports layered SHELL181 models for native MAPDL pressure solving. Separate native 2D plane-stress joint models activate one cohesive interface at a time; they are not ACP layered-solid exports. The native axisymmetric thermal model is a separate response to a specified wall pulse. Thermal fields were not transferred to the structural or joint models because actual firing loads and local thermal geometry are absent. The unsymmetric two-pass stack can couple extension and bending/twist, and the thicker alternatives need caution with the shell approximation.

Native runtime, ACP export, geometry, force equilibrium, thermal mesh/time-step sensitivity and an independent heat balance were checked. The two-pass pressure mesh change is about 6% in radial displacement. CF/epoxy onset changes about 6% with joint mesh refinement; epoxy/aluminium onset changes about 20%, while its increment control changes less than 0.1%. These finite controls disclose an unresolved joint mesh limit rather than claiming universal convergence. Preserve failed runs and distinguish numerical nonconvergence, material-range limits, damage initiation and loss of pressure containment. Do not select a production layer count from uncalibrated cohesive parameters.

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

The preliminary ACP reference is `runs/acp_probe_004/booster_reference.acph5`. The actual first-run laminates are `runs/acp_build_002/passes_{2,4,6}.acph5` and the refined two-pass `runs/acp_build_003/passes_2.acph5`; keep sibling CDB files with them. [Final run registry](validation/first_run_registry.json) distinguishes published evidence, superseded attempts and unused prepared inputs. The native launchers use immutable run IDs and refuse an existing run folder or an already active native process. Before any rerun, read the operations record; the bounded first-run queue is complete and no further solver cases are queued.
