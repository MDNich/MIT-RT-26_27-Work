# Iris CFRP case: issue 13

Completed first-run screening for [CFRP case FEA](https://github.com/MDNich/MIT-RT-Simulation-Requests/issues/13), using native ANSYS ACP/MAPDL and the supplied end-ring CAD. Both cure holds use identical final properties, as requested.

**Final deliverables:** [six-slide RT Beamer deck](docs/end-ring-slides.pdf) · [editable LaTeX](docs/end-ring-slides.tex) · [self-contained source bundle](docs/end-ring-slides-source.zip) · [build instructions](docs/BUILD.md) · [review record](validation/end_ring_publication_review.json).

**Complete within the requested scope.** All 12 main end-ring cases finished. The user explicitly skipped the two prepared forward mesh/increment refinements; their inputs remain preserved and are excluded from dispatch. No further native runs are queued. Forward convergence is therefore not quantified. All final graphs use genuine Matplotlib PGF/pdfLaTeX, with vector PDFs and editable PGF sources.

## Main results

- **Local bond screening:** the assumed epoxy/aluminium interface softens first. Nozzle onset is about **710--730 psi with 5 thou** and **790 psi with 10 thou**, including the completed nozzle controls. Forward main-case onset is about **610/670 psi** for 5/10 thou. These are equivalent axial loads, not pressure-containment or burst results.
- **Clearance limits:** the forward 5-thou model reaches omitted unbonded-tip contact around **700--760 psi**; 10 thou reaches it around **1450--1490 psi**. Curves are limited to the positive-clearance prefix. At the first saved state above 850 psi, the forward 10-thou cases retain about **0.10 mm** clearance; the 5-thou cases have crossed contact. The independent clearance calculation uses native displacement fields, cross-checked against existing final-state native POST1 exports for every main case.
- **ACP pressure:** at 850 psi, mid-length radial expansion is about **0.083 / 0.021 / 0.013 mm** for **2 / 4 / 6 passes**. The two-pass mesh change is about **6%**.
- **Thermal pulse:** an illustrative 100 K solid-bore pulse lasting 10 s gives a **3.5 K** interface rise after about **43 s**; the independent thermal peak differs by about **0.5%**. This is not a firing or cure simulation and was not coupled to the joint.

The native 5.800-inch forward metal is unchanged. The user-approved larger local winding gives **5.810/5.820-inch carbon ID** with 5/10-thou adhesive. The 3D mirror sector preserves the radial holes. The nozzle model uses the actual axisymmetric metal, grooves and bonded cut-end lip. Both fitting models use two effective balanced carbon bands, separately from the ACP shell laminate. See the [CAD audit](validation/ring_cad_audit_20261204.json), [forward model definition](configs/forward_ring_20261204/definition.json) and [finite case registry](validation/forward_ring_registry.json).

These are screening results with estimated laminate properties and a shared uncalibrated cohesive law. They do not establish a qualified adhesive thickness, minimum winding count or physical burst pressure. Actual interface data, the seal load path, unbonded contact and remote winding transition remain important limits.

## Evidence and archived studies

The [combined numerical summary](validation/end_ring_summary.json), [forward audit](validation/forward_ring_results.json), [cohesive verification](validation/cohesive_initiation_verification.json) and [clearance cross-check](validation/forward_gap_decoder_native_check.json) distinguish native results from independent postprocessing. The completed nozzle mesh/increment checks change corrected initiation by about **3% / less than 1%**. All failed attempts, warnings and sealed inputs are retained. Large local native binaries are indexed in [the forward archive manifest](validation/forward_retained_native_binaries.json), [nozzle archive manifest](validation/ring_retained_native_binaries.json) and [first-run archive manifest](validation/retained_native_binaries.json).

**Interpretation correction:** earlier joint decks used the first positive `SEND,DAMAGE` energy output as initiation. That is superseded by verified native traction/separation softening. Uniform opening, shear, mixed and compression patches and independent nodal reconstruction verify the corrected interpretation. The archived [initial first-run deck](docs/first-run-slides.pdf) and [nozzle-only deck](docs/ring-revision-slides.pdf), with their source bundles, remain historical records; their old onset labels are withdrawn. Tube expansion and thermal findings are unaffected. The [input-audit report](docs/input-audit.pdf) predates the later geometry/thickness decisions and is also retained.

## Confirmed inputs

- Booster case length 48 in (1219.2 mm), composite ID 5.625 in (142.875 mm), operating pressure 850 psi (about 5.86 MPa), winding directions plus/minus 54.73 degrees from the axis, fibre volume fraction 0.66.
- User clarification: one layer means a single end-to-end winding pass without carbon fibre overlapping itself, with cured thickness 0.1515 in (about 3.85 mm). This supersedes the issue's forward/back-pair terminology. Two such passes sum nominally to about 7.70 mm; coverage and interweaving still need an explicit modelling approximation.
- Potted length is 0.35 times 5.625 in, about 50 mm. Candidate cure holds are 80 C for 1 hour and 55 C for 2 hours; ramps and cooling are unspecified.
- User-supplied STEP files are archived byte-for-byte in `inputs/geometry`. OpenCASCADE import verifies one annular solid per file. The booster liner has ID 130.175 mm, OD 142.875 mm and thickness 6.35 mm. Neither file includes aluminium hardware or a CFRP wall.
- The two issue datasheets are archived in `inputs/sources`. Toray's composite test values use #2592 resin, not MAX HTE. MAX HTE's published shear strengths are test results, not calibrated interface cohesive laws.

## Inputs needed for the design result

1. Winding coverage/interweaving, manufacturing/void assumptions and final properties corresponding to the candidate cure schedules.
2. Confirm the local diameter transition and adhesive clearances, aluminium alloy, surface preparation, pressure seal diameter and axial load path. Ring/lip shape now comes from supplied CAD; the revised nozzle model applies the selected thickness to both bonded surfaces as a screening assumption.
3. Pressure/time and wall-heating/exposure history, initial temperature, external cooling and liner/interface thermal properties. Previous Iris thermal histories are exploratory and are not silently reused.
4. Temperature-dependent laminate properties and separate traction/separation or fracture data for ply/ply, CF/epoxy and epoxy/aluminium interfaces. Missing data may support explicitly labelled screening assumptions, but not a validated minimum layer count.
5. Required design/proof factor and acceptance definition (damage initiation versus pressure containment).

See `configs/study_scope.json` for supplied values and unresolved fields. Single-pass thickness, potted length and candidate cure holds are recorded from the user. Qualified material data, the remote diameter transition and firing heat history remain outstanding.

## Implemented first-run analysis and limits

ACP uses the final cured lamina material properties; modelling the cure process is not a prerequisite for the structural study. Predicting differences between the two cure schedules requires corresponding final-property data, or a resin-calibrated ACCS cure workflow. ACCS installation and licensing have not been verified.

ACP defines alternating +/-54.73 degree ideal plies and exports layered SHELL181 models for native MAPDL pressure solving. The current nozzle joint is axisymmetric and the forward joint is a native 3D sector, both with effective balanced stiffness and one active cohesive separation location per case. They are not ACP layered-solid exports. The separate axisymmetric thermal model uses a specified wall pulse; no firing load or cure residual stress was inferred. The unsymmetric two-pass shell stack can couple extension and bending/twist, and thicker alternatives need caution with the shell approximation.

Native runtime, geometry, force equilibrium, material-output interpretation, thermal mesh/time-step sensitivity and independent heat balance were checked. The two-pass pressure mesh change is about 6%; completed nozzle initiation controls change about 3% and less than 1%. Forward mesh/increment refinements were skipped by user request. Preserve the distinction between numerical convergence, material-range limits, damage initiation and loss of pressure containment.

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
