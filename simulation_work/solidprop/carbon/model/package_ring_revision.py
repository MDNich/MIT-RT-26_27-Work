"""Archive editable LaTeX, figure sources and the numerical extracts needed to rebuild."""
from pathlib import Path
import json,zipfile
ROOT=Path(__file__).resolve().parents[1]
paths=list((ROOT/'docs').glob('ring-revision-*.tex'))
paths+=list((ROOT/'docs/figures').glob('ring_*.pdf'))+list((ROOT/'docs/figures').glob('ring_*.pgf'))
paths+=[ROOT/p for p in ['docs/BUILD.md','model/make_ring_figures.py','model/make_ring_tables.py',
    'validation/ring_revision_results.json','validation/ring_revision_registry.json','validation/ring_cad_audit_20261204.json',
    'validation/ring_cad_source_manifest_20261204.json','validation/first_run_results.json',
    'validation/ring_unbonded_gap_audit.json',
    'configs/ring_revision_20261204/nozzle_5_cf_pilot_001/case_metadata.json',
    'inputs/sources/rt-triangular-leading-edge-template.tex']]
r=json.loads((ROOT/'validation/ring_revision_results.json').read_text())
paths+=[ROOT/'runs'/row['readback_run']/'joint_history.csv' for row in r['primary_cases']+r['controls'] if 'readback_run' in row]
target=ROOT/'docs/ring-revision-slides-source.zip'
with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED) as z:
    for p in sorted(set(paths)):z.write(p,p.relative_to(ROOT))
    z.writestr('README.md','''# Iris native fitting revision: editable Beamer source

From docs, run twice:
`pdflatex -interaction=nonstopmode -halt-on-error ring-revision-slides.tex`

All required figure PDFs and generated tables are included. To regenerate
figures and tables, run `python3 model/make_ring_tables.py` and
`python3 model/make_ring_figures.py` from the bundle root with pdfLaTeX on PATH.
Python requires NumPy and Matplotlib. The plots use the genuine PGF/pdfLaTeX
backend. These commands do not launch a native solver.

Full native inputs, retained logs, geometry and audit code are in:
https://github.com/MDNich/MIT-RT-26_27-Work/tree/main/simulation_work/solidprop/carbon

This is local nozzle-joint screening, not a validated physical burst result.
The supplied forward-ring diameter conflicts with the specified case ID;
the forward-ring model remains pending an assembly decision.
''')
with zipfile.ZipFile(target) as z:assert z.testzip() is None
print(target, target.stat().st_size)
