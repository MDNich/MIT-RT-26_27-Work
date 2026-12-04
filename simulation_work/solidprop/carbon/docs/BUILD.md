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
The forward-ring fit remains a separate unresolved input.

The clearance audit reads the completed native displacement extraction and checks
the original DB/RST hashes in `../validation/ring_retained_native_binaries.json`.
It performs no solve. These large native binaries are retained locally, while
input decks, logs and CSV evidence are tracked. The source bundle includes the
audited results and can regenerate figures/tables without the native binaries;
use its README for that shorter workflow.
