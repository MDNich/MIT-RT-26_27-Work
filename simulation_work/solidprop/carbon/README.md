# Iris CFRP case: issue 13

Study requested on 3 December 2026: [CFRP case FEA](https://github.com/MDNich/MIT-RT-Simulation-Requests/issues/13). Start with the booster using ANSYS Composite PrepPost (ACP), structural analysis and transient thermal analysis. All durable study work belongs here. The former Iris and power-board campaigns remain closed.

**Status: geometry and native workflow checks passed; design analysis awaits missing inputs. No minimum layer count, failure pressure or thermal lifetime has been established.**

Read the [LaTeX input audit and workflow verification](docs/input-audit.pdf) ([editable source](docs/input-audit.tex)). ACP successfully imported and saved the booster reference mesh with explicit MKS units. Native MAPDL steady conduction agrees with an analytical benchmark; this uses synthetic properties and is not a firing simulation. [Audited records](validation/native_preflight.json) distinguish these checks from design results.

## Confirmed inputs

- Booster case length 48 in (1219.2 mm), composite ID 5.625 in (142.875 mm), operating pressure 850 psi (about 5.86 MPa), winding directions plus/minus 54.73 degrees from the axis, fibre volume fraction 0.66.
- A manufactured winding layer is one forward/back pass pair. Its cured thickness is not provided. Two model plies do not by themselves establish the thickness of one manufactured layer; interweaving needs an explicit approximation.
- User-supplied STEP files are archived byte-for-byte in `inputs/geometry`. OpenCASCADE import verifies one annular solid per file. The booster liner has ID 130.175 mm, OD 142.875 mm and thickness 6.35 mm. Neither file includes aluminium hardware or a CFRP wall.
- The two issue datasheets are archived in `inputs/sources`. Toray's composite test values use #2592 resin, not MAX HTE. MAX HTE's published shear strengths are test results, not calibrated interface cohesive laws.

## Inputs needed for the design result

1. Cured thickness per forward/back layer (or cured tow width/thickness and coverage), actual cure cycle, and manufacturing/void assumptions.
2. Aluminium end-fitting geometry, alloy, overlap length, bondline thickness, surface preparation, pressure seal diameter and axial load path. These determine the debonding stress field.
3. Pressure/time and wall-heating/exposure history, initial temperature, external cooling and liner/interface thermal properties. Previous Iris thermal histories are exploratory and are not silently reused.
4. Temperature-dependent laminate properties and separate traction/separation or fracture data for ply/ply, CF/epoxy and epoxy/aluminium interfaces. Missing data may support explicitly labelled screening assumptions, but not a validated minimum layer count.
5. Required design/proof factor and acceptance definition (damage initiation versus pressure containment).

See `configs/study_scope.json` for supplied values and unresolved fields. The user has been asked for the primary geometry/thickness/heating inputs; preparation and solver checks can continue while awaiting them.

## Intended analysis and acceptance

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
