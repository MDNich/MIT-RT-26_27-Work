# Build the RT-template Beamer deck

The editable main file is `first-run-slides.tex`. Its preamble follows the
triangular-leading-edge slide supplied in the RT simulation requests repository;
the original source is retained in `../inputs/sources`.

From the carbon study root:

```bash
PATH=/Library/TeX/texbin:$PATH python3 model/make_first_run_tables.py
PATH=/Library/TeX/texbin:$PATH python3 model/make_first_run_figures.py
cd docs
pdflatex -interaction=nonstopmode -halt-on-error first-run-slides.tex
pdflatex -interaction=nonstopmode -halt-on-error first-run-slides.tex
```

Requirements: Python with NumPy and Matplotlib; pdfLaTeX with Beamer, Madrid,
PGF/TikZ, booktabs, array and siunitx. Plot generation uses the actual Matplotlib
PGF/pdfLaTeX backend and `text.usetex=True`. All four figure PDFs and editable PGF
sources are in `figures/`. The included figure PDFs allow rebuilding the deck
without Python.

`../validation/first_run_results.json` is the numerical source for generated
LaTeX tables. `../model/audit_first_run.py` re-audits retained native evidence;
its native-binary hash checks require local solver results listed in
`../validation/retained_native_binaries.json`. Native re-execution needs the
licensed ANSYS/Parallels runtime and new immutable run IDs; read OPERATIONS first.
Do not blindly rerun launch commands or overwrite existing run folders.


## Native fitting revision

The later deck is `ring-revision-slides.tex`. It preserves the first-run deck
and uses the same RT Beamer preamble. From the study root:

```bash
python3 model/audit_ring_gap.py nozzle_gap_readback_001
python3 model/audit_ring_results.py
python3 model/make_ring_tables.py
PATH=/Library/TeX/texbin:$PATH python3 model/make_ring_figures.py
cd docs
pdflatex -interaction=nonstopmode -halt-on-error ring-revision-slides.tex
pdflatex -interaction=nonstopmode -halt-on-error ring-revision-slides.tex
```

`model/package_ring_revision.py` packages the source and required assets.
The source bundle can compile the PDF without a solver or Python; regenerating
plots uses NumPy, Matplotlib and genuine PGF/pdfLaTeX. Geometry re-audit additionally
requires OpenCASCADE Python bindings (OCP); native mesh regeneration needs Gmsh.
The tested CAD/mesh environment is Gmsh 4.15.2 with OCP. The native solver is
ANSYS 2026 R1.02, two SMP cores, through the explicit serial ring launcher.
Read `../OPERATIONS.md` before native re-execution; always use a fresh run ID.
The figures use CAD-derived sections and native reaction histories.
That archived deck predates the user-approved larger local winding for the forward ring.
Its energy-based initiation labels are superseded by the combined deck and
`validation/cohesive_initiation`; retain the old bundle as historical evidence.

The clearance audit reads the completed native displacement extraction and checks
the original DB/RST hashes in `../validation/ring_retained_native_binaries.json`.
It performs no solve. These large native binaries are retained locally, while
input decks, logs and CSV evidence are tracked. The source bundle includes the
audited results and can regenerate figures/tables without the native binaries;
use its README for that shorter workflow.


## Combined native end-ring deck

The latest source is `end-ring-slides.tex`; the earlier two decks are preserved.
The user skipped the two prepared forward refinement runs. The final build uses only completed main cases and existing exports; no solver is dispatched:

```bash
python3 model/extract_cohesive_initiation.py --main-cases
python3 model/audit_cohesive_verification.py --finalize
python3 model/audit_forward_results.py
python3 model/verify_forward_gap_exports.py
python3 model/make_end_ring_tables.py
PATH=/Library/TeX/texbin:$PATH python3 model/make_end_ring_figures.py
cd docs
pdflatex -interaction=nonstopmode -halt-on-error end-ring-slides.tex
pdflatex -interaction=nonstopmode -halt-on-error end-ring-slides.tex
```

The editable source bundle includes the required figure PDFs, tables, retained
CSV histories and audited JSON. Regenerating the combined figures/tables needs
NumPy, Matplotlib and pdfLaTeX. The independent 3D gap audit additionally needs SciPy and ansys-mapdl-reader
and retained local DB/RST files. No build command launches a solver.
The 3D diagram displays corner facets of the exterior quadratic mesh; internal
coincident faces are removed for rendering only. The solved mesh is unchanged.

Native cohesive read-back requires `ansys-mapdl-reader` and completed local RST
files. The initiation audit checks native SS/SD stiffness loss against the BILI
jump threshold, independently reconstructs first-step integration-point jumps,
and compares final traction means to native POST1 exports. `SEND,DAMAGE` is
retained as an energy event, not used as an onset flag. The publication builder
refuses to proceed without the corrected verification record.

The readback commands require the Python environment containing `ansys-mapdl-reader`.
The final displacement cross-check compares all nodes against native POST1
exports at the final saved state of each of the six forward cases. All 50 state
times are checked; an additional all-time native re-export was not performed.
Forward mesh/increment convergence is not claimed. The prepared refinement
inputs remain archived and are excluded from dispatch by the registry.

`python3 model/finish_forward_comparison.py` performs the complete audit, build,
source-package rebuild and render comparison without launching ANSYS. Its final
preparation receipt is not a substitute for visually inspecting the rendered
pages before publishing.
