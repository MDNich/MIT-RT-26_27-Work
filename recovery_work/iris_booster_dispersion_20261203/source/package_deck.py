"""Create a self-contained TeX deck archive with its exact figure assets."""
from pathlib import Path
import zipfile

root = Path(__file__).resolve().parents[1]
assets = [*sorted((root/'docs/slides').glob('*.tex')),
          *sorted((root/'figures').glob('*.pdf')),
          *sorted((root/'figures').glob('*.pgf')),
          *sorted((root/'figures').glob('*-img*.png'))]
with zipfile.ZipFile(root/'docs/slides/iris-booster-dispersion_source.zip',
                     'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for path in assets:
        z.write(path, path.relative_to(root).as_posix())
    z.writestr('BUILD.txt', '''Iris booster recovery dispersion, 3 December 2026

Build the deck with pdfLaTeX (TeX Live/MacTeX):
  cd docs/slides
  latexmk -pdf -interaction=nonstopmode -halt-on-error iris-booster-dispersion.tex
  latexmk -pdf -interaction=nonstopmode -halt-on-error iris-booster-slide4-satellite.tex

Requires Beamer and Latin Modern. Figure PDFs and their Matplotlib PGF sources
are included, along with the standalone full-flight satellite slide and its
raster basemap assets. The PGF files use pdfLaTeX and Latin Modern serif.

Full numerical sources, inputs, and results are in the 26-27 work repository:
recovery_work/iris_booster_dispersion_20261203/
https://github.com/MDNich/MIT-RT-26_27-Work/tree/main/recovery_work/iris_booster_dispersion_20261203
''')
print('Packaged', len(assets), 'TeX and figure assets')
