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
