# FAR map overlay, without rerunning the simulations

The user requested the existing two dispersion clouds on a FAR satellite-view
background at `85WR+VP Randsburg, California`. No simulation or recovery
integration is rerun. The original URRG trajectory files and PDFs are retained.
Only the map origin, background and presentation labels change. This does not
recalculate trajectories for FAR's elevation, terrain, atmosphere or weather.

The supplied short plus code expands to **857485WR+VP**. Its cell center is
**35.3471875 degrees N, 117.8081875 degrees W**, corresponding to
**MGRS 11S MV 26563 11845** (`11SMV2656311845`). The MGRS digits express a 1 m
grid cell containing the plus-code center, not additional positional accuracy.
The plus-code cell spans 35.347125 to 35.347250 degrees N and
117.808250 to 117.808125 degrees W.

The regional short code was recovered using the nearby coordinate on the
[official FAR-OUT site page](https://www.faroutlaunch.org/about-far), then decoded
with Google's [Open Location Code implementation](https://github.com/google/open-location-code).
The requested plus-code center, rather than the separate driving-directions
coordinate, is the plotted origin. MGRS conversion uses GEOTRANS via `mgrs`,
cross-checked against PROJ's EPSG:32611 UTM easting/northing. Inputs, package
versions, grid-cell bounds and conversion provenance are in
`../../inputs/far/site.json`.

The cached USDA/USGS NAIP orthoimagery uses a WGS84 azimuthal equidistant
projection centered on that point. The plot axes, landing offsets, north-up
orientation and common +/-16 mile map scale are retained. The empirical R95
values remain **9.32 miles for the booster** and **5.86 miles for the sustainer**.
Orange landing markers, real pdfLaTeX/Latin Modern text, PGF sources and a
300 dpi map background are preserved.

- [Booster PDF](figures/iris-booster-dispersion-20mph-far.pdf)
- [Sustainer PDF](figures/iris-sustainer-dispersion-20mph-far.pdf)

From the study root, with the existing plotting dependencies, replot from the
archived data and imagery (no simulation commands):

```bash
python3 source/plot_dispersion.py --overlay-site inputs/far/site.json --output-dir overlays/far
```

To reproduce the coordinate conversion or refresh imagery separately:

```bash
python3.13 -m pip install --target work/geolib -r source/geography-requirements.txt
PYTHONPATH=work/geolib python3.13 source/resolve_far_site.py
python3 source/fetch_urrg_imagery.py --folder inputs/far/imagery --image-name far-ortho.jpg
```

`results/validation.json` compares the original and overlay landing tables and
statistics, verifies that native/recovery data hashes are unchanged, and records
visual checks of both final PDFs.
