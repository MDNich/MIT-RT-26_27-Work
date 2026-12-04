"""Package the editable Beamer deck and its figure/table reproduction inputs."""
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
paths = list((ROOT / 'docs').glob('first-run-*.tex'))
paths += list((ROOT / 'docs/figures').glob('first_run_*.pdf'))
paths += list((ROOT / 'docs/figures').glob('first_run_*.pgf'))
paths += [ROOT / p for p in (
    'docs/BUILD.md',
    'inputs/sources/rt-triangular-leading-edge-template.tex',
    'model/make_first_run_figures.py',
    'model/make_first_run_tables.py',
    'configs/first_run_assumptions.json',
    'validation/first_run_results.json',
    'validation/first_run_registry.json',
    'validation/independent_thermal.csv',
    'validation/independent_thermal.json',
    'runs/thermal_time_001/thermal_history.csv',
)]
results = json.loads((ROOT / 'validation/first_run_results.json').read_text())
paths += [ROOT / 'runs' / row['run'] / 'joint_history.csv'
          for row in results['joints']]
target = ROOT / 'docs/first-run-slides-source.zip'
with zipfile.ZipFile(target, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
    for path in sorted(set(paths)):
        archive.write(path, path.relative_to(ROOT))
    archive.writestr('README.md', '''# Editable first-run Beamer source

From `docs`, run twice:
`pdflatex -interaction=nonstopmode -halt-on-error first-run-slides.tex`

The figure PDFs and generated tables are included. To regenerate them from
the included numerical extracts, run the two Python commands in docs/BUILD.md
from this bundle's root. Python needs NumPy and Matplotlib; plots use genuine
PGF/pdfLaTeX rendering. No native solver is launched by these build commands.

This source bundle is sufficient to rebuild the slides and figures. Full native
input decks, logs and evidence audit code are in the carbon study GitHub folder:
https://github.com/MDNich/MIT-RT-26_27-Work/tree/main/simulation_work/solidprop/carbon
Large native result/database binaries are retained locally, not in this bundle.
The final run registry records rejected, superseded and unused cases.
''')
with zipfile.ZipFile(target) as archive:
    assert archive.testzip() is None
    print(f'{target}: {len(archive.namelist())} entries, {target.stat().st_size} bytes')
