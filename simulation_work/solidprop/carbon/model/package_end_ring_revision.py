"""Self-contained editable Beamer source with audited presentation inputs."""
from pathlib import Path
import json,zipfile
ROOT=Path(__file__).resolve().parents[1]
paths=list((ROOT/'docs').glob('end-ring-*.tex'))
paths+=list((ROOT/'docs/figures').glob('end_ring_*.pdf'))+list((ROOT/'docs/figures').glob('end_ring_*.pgf'))
paths+=[ROOT/'docs/figures'/f'first_run_{name}.{ext}' for name in ['pressure','thermal'] for ext in ['pdf','pgf']]
paths+=[ROOT/p for p in ['docs/BUILD.md','model/make_end_ring_figures.py','model/make_end_ring_tables.py','model/make_first_run_figures.py',
    'validation/first_run_results.json','validation/independent_thermal.csv','validation/ring_revision_results.json',
    'validation/ring_cad_audit_20261204.json','validation/ring_cad_source_manifest_20261204.json',
    'validation/forward_ring_results.json','validation/forward_ring_registry.json','validation/forward_unbonded_gap_audit.json',
    'validation/forward_interface_benchmark.json','validation/forward_gap_decoder_native_check.json','validation/forward_geometry_figure_source.json','validation/end_ring_summary.json',
    'inputs/sources/rt-triangular-leading-edge-template.tex']]
no=json.loads((ROOT/'validation/ring_revision_results.json').read_text());fwd=json.loads((ROOT/'validation/forward_ring_results.json').read_text());first=json.loads((ROOT/'validation/first_run_results.json').read_text())
paths+=[ROOT/'runs'/r.get('readback_run',r['run'])/'joint_history.csv' for r in no['primary_cases']+no['controls']+fwd['cases'] if 'first_damage_equivalent_psi' in r]
paths+=[ROOT/'runs'/r['run']/'joint_history.csv' for r in first['joints']]
paths+=[ROOT/'runs/thermal_time_001/thermal_history.csv']
paths+=list((ROOT/'validation/cohesive_initiation').glob('*.json'))
paths+=[ROOT/'validation/cohesive_initiation_verification.json',ROOT/'validation/cohesive_point_layout_checks.json',ROOT/'validation/cohesive_uniform_patch_decoded.json']
target=ROOT/'docs/end-ring-slides-source.zip'
with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED) as z:
    for p in sorted(set(paths)):
        assert p.is_file(),p
        z.write(p,p.relative_to(ROOT))
    z.writestr('README.md','''# Iris CFRP case and native end rings

Compile from docs, twice:
`pdflatex -interaction=nonstopmode -halt-on-error end-ring-slides.tex`

All required PDF figures and generated LaTeX tables are included. To regenerate
these scientific plots and tables, put pdfLaTeX on PATH and run from the root:

```
python3 model/make_first_run_figures.py
python3 model/make_end_ring_tables.py
python3 model/make_end_ring_figures.py
```

Python requires NumPy and Matplotlib. All figures use genuine PGF/pdfLaTeX;
no native solver is required for this presentation rebuild. The 3D figure uses
stored exterior facets of the solved mesh; it does not regenerate geometry.
Native input decks, CAD, diagnostics and reproduction scripts are preserved at:
https://github.com/MDNich/MIT-RT-26_27-Work/tree/main/simulation_work/solidprop/carbon

These are separate ACP tube, native thermal and local joint screening models.
Both cure holds use identical final properties. The rings are kept unchanged,
with the user-approved larger local winding. Uncalibrated material/interface
laws and omitted-contact limits prevent a qualified minimum pass count or
physical burst-pressure conclusion.
The two prepared forward refinement runs were skipped by user request;
forward mesh and increment convergence are not quantified. The final native
displacement exports were cross-checked without another ANSYS launch.
''')
with zipfile.ZipFile(target) as z:assert z.testzip() is None
print(target,target.stat().st_size)
