# Iris CFRP case: issue 13

Study requested on 3 December 2026: [CFRP case FEA](https://github.com/MDNich/MIT-RT-Simulation-Requests/issues/13). Start with the booster using ANSYS Composite PrepPost (ACP), structural analysis and transient thermal analysis. All durable study work belongs here. The former Iris and power-board campaigns remain closed.

**Interpretation correction verified on completed cases:** the previous joint “damage-onset” numbers used `SEND,DAMAGE`, an energy output. Native traction/separation read-back shows earlier shear softening, so those onset numbers and their convergence percentages are superseded by the verified native traction/separation audit. Raw solves and historical slide decks are retained; their onset labels are superseded. Tube expansion and thermal results are unaffected.

**Status: the first run and the CAD-based nozzle bondline revision are complete and audited. The user resolved the forward-ring fit by keeping the metal and enlarging the local winding; all six native 3D main cases are complete. Final forward controls and publication remain pending. Both cure schedules use identical final properties, as requested. A qualified minimum pass count or burst pressure has not been established.**

**Current execution status (5 December):** no solver is running. The uniform-patch shear selector and tied-edge ETABLE averaging checks have been corrected using preserved native results; no main solve was repeated. The native clearance cross-check and two selected forward refinement cases have not started. Host space is about 200 GB, below the existing 250 GB dispatch reserve; only about 2.8 GB of additional duplicate study binaries are available for possible verified cleanup. Final publication remains held.

**4 December fitting revision:** the six nozzle cases and the selected mesh/increment controls are complete. Both supplied SolidWorks parts were copied from repository `tmp`, exported natively, and checked in [the CAD audit](validation/ring_cad_audit_20261204.json). The revised nozzle model includes the actual metal, grooves and bonded cut-end lip, with **5/10-thou adhesive (0.127/0.254 mm)** on the cylindrical and end-face bonds. The metal geometry is preserved; local carbon ID increases by twice the bondline thickness.

[Archived nozzle fitting deck; onset labels superseded](docs/ring-revision-slides.pdf) · [editable LaTeX](docs/ring-revision-slides.tex) · [source bundle](docs/ring-revision-slides-source.zip) · [numerical audit](validation/ring_revision_results.json) · [build instructions](docs/BUILD.md).

Corrected native traction/separation read-back gives nozzle epoxy/aluminium softening at about **730/790 psi equivalent axial load** for 5/10 thou. The 5-thou mesh control gives about **710 psi** (3% lower); halving the increment gives the same rounded **730 psi**. Carbon/epoxy starts around **970/1,030 psi**. The ply proxy does not soften within the applicable computed prefix. The small uniform-patch verification now passes; the combined final deck still awaits the forward controls and final review. These are local axisymmetric pull models with effective carbon stiffness, not ACP layered-solid or physical burst predictions. The [saved-displacement clearance audit](validation/ring_unbonded_gap_audit.json) bounds interpretation before omitted unbonded-tip contact closes; high-load tails are not capacities. The corrected point read-backs are in [cohesive initiation](validation/cohesive_initiation).

**Forward-ring fit resolved:** the user selected the native **5.800 in OD** ring with larger local winding. Including adhesive gives **5.810/5.820 in local carbon ID** for 5/10 thou. The native 3D sector preserves all radial holes; its small-load force/volume audits passed. An analytical interface patch and a fresh full pilot pass, with strict solid checks and an explicit exception for documented collapsed-edge interface diagnostics. All six revision-003 comparisons completed with zero native solver errors. Both mid-wall proxies show no native traction/separation softening along their computed paths, but interpretation is capped before omitted tip contact closes. The 5/10-thou mid-wall closure brackets are about 700--730/1460--1490 psi equivalent axial load. The two aluminium-interface cases complete numerically; native shear softening begins around 600/660 psi for 5/10 thou. In the 5-thou case, unbonded-tip contact would begin around 730--760 psi equivalent axial load, after softening but before the later energy event. Its usable range is therefore capped before closure; the no-contact model does not establish the 850 psi assembly response. See the [forward definition](configs/forward_ring_20261204/definition.json) and [run registry](validation/forward_ring_registry.json). The [revised specification](configs/ring_lip_revision_20261204.json) and [finite run registry](validation/ring_revision_registry.json) retain the assumptions and completed cases.

The following first-run results and deck are preserved as separate evidence; the earlier joint used a smooth sleeve and a different bond thickness.

[Six-slide RT-template Beamer deck](docs/first-run-slides.pdf) · [editable LaTeX](docs/first-run-slides.tex) · [source bundle](docs/first-run-slides-source.zip) · [build instructions](docs/BUILD.md) · [numerical audit](validation/first_run_results.json).

At 850 psi, predicted mid-length radial expansion is about **0.083 / 0.021 / 0.013 mm** for **2 / 4 / 6 single passes**. The earlier smooth-sleeve joint used a different geometry and bond thickness. Its historical energy-event numbers are retained in the archived deck but withdrawn as initiation claims. The native-CAD comparison supersedes those joint conclusions; none of these models establishes burst pressure.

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
2. Confirm the local diameter transition and adhesive clearances, aluminium alloy, surface preparation, pressure seal diameter and axial load path. Ring/lip shape now comes from supplied CAD; the revised nozzle model applies the selected thickness to both bonded surfaces as a screening assumption.
3. Pressure/time and wall-heating/exposure history, initial temperature, external cooling and liner/interface thermal properties. Previous Iris thermal histories are exploratory and are not silently reused.
4. Temperature-dependent laminate properties and separate traction/separation or fracture data for ply/ply, CF/epoxy and epoxy/aluminium interfaces. Missing data may support explicitly labelled screening assumptions, but not a validated minimum layer count.
5. Required design/proof factor and acceptance definition (damage initiation versus pressure containment).

See `configs/study_scope.json` for supplied values and unresolved fields. Single-pass thickness, potted length and candidate cure holds are recorded from the user. Qualified material data, the remote diameter transition and firing heat history remain outstanding.

## Implemented first-run analysis and limits

ACP uses the final cured lamina material properties; modelling the cure process is not a prerequisite for the structural study. Predicting differences between the two cure schedules requires corresponding final-property data, or a resin-calibrated ACCS cure workflow. ACCS installation and licensing have not been verified.

ACP defines alternating +/-54.73 degree ideal plies and exports layered SHELL181 models for native MAPDL pressure solving. Separate native 2D plane-stress joint models activate one cohesive interface at a time; they are not ACP layered-solid exports. The native axisymmetric thermal model is a separate response to a specified wall pulse. Thermal fields were not transferred to the structural or joint models because actual firing loads and local thermal geometry are absent. The unsymmetric two-pass stack can couple extension and bending/twist, and the thicker alternatives need caution with the shell approximation.

Native runtime, ACP export, geometry, force equilibrium, thermal mesh/time-step sensitivity and an independent heat balance were checked. The two-pass pressure mesh change is about 6% in radial displacement. Earlier joint convergence percentages based on the damage-energy event are superseded by the corrected native traction/separation audit. Preserve failed runs and distinguish numerical nonconvergence, material-range limits, damage initiation and loss of pressure containment. Do not select a production layer count from uncalibrated cohesive parameters.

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
