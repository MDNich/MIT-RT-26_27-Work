"""Portable Beamer source with all PDFs and the PGF raster-image sidecars."""
from pathlib import Path
import zipfile

root = Path(__file__).resolve().parents[1]
assets = [*sorted((root/'docs/slides').glob('*.tex')),
          *sorted((root/'figures').glob('*.pdf')),
          *sorted((root/'figures').glob('*.pgf')),
          *sorted((root/'figures').glob('*-img*.png'))]
with zipfile.ZipFile(root/'docs/slides/iris-booster-main-only_source.zip', 'w',
                     compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for p in assets:
        z.write(p, p.relative_to(root).as_posix())
    z.writestr('BUILD.txt', '''Iris booster main-only recovery, 4 December 2026

Build with pdfLaTeX (TeX Live/MacTeX), Beamer and Latin Modern:
  cd docs/slides
  latexmk -pdf -interaction=nonstopmode -halt-on-error iris-booster-main-only.tex

Matplotlib PGF sources and their image assets are included. Every spatial
dispersion figure uses USGS/USDA orthoimagery centred on the URRG launch pad.
Numerical inputs, scripts, results, and README are in the repository:
recovery_work/iris_booster_main_only_20261204/
https://github.com/MDNich/MIT-RT-26_27-Work
''')
print('Packaged', len(assets), 'source and figure assets')
