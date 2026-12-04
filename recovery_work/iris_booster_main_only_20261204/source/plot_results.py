"""PGF/pdfLaTeX serif figures; every spatial footprint has georeferenced imagery."""
from pathlib import Path
import csv
import hashlib
import json
import re
import subprocess
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use('pgf')
matplotlib.rcParams.update({
    'pgf.texsystem': 'pdflatex', 'text.usetex': True, 'pgf.rcfonts': False,
    'font.family': 'serif', 'font.serif': ['Latin Modern Roman'], 'font.size': 11,
    'pgf.preamble': r'\usepackage[T1]{fontenc}\usepackage{lmodern}',
    'axes.labelsize': 12, 'axes.titlesize': 13, 'lines.linewidth': 1.7,
    'axes.spines.top': False, 'axes.spines.right': False,
})
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[1]
s = json.loads((ROOT / 'results/summary.json').read_text())
v = json.loads((ROOT / 'results/native-validation.json').read_text())
rows = list(csv.DictReader((ROOT / 'results/ensemble.csv').open()))
native = json.loads((ROOT / 'results/native/full-flights.json').read_text())
COLORS = {'main10': '#08357E', 'baseline': '#38761D', 'main25_reference': '#FF7F0E'}
LABELS = {'main10': '10 ft main at apogee', 'baseline': 'Drogue + 8.01 ft main',
          'main25_reference': '25 ft/s sizing reference'}
FT = .3048


def save(fig, name):
    fig.savefig(ROOT / f'figures/{name}.pgf', bbox_inches='tight')
    fig.savefig(ROOT / f'figures/{name}.pdf', bbox_inches='tight')
    subprocess.run(['pdftoppm', '-scale-to', '2000', '-png', '-singlefile',
                    str(ROOT / f'figures/{name}.pdf'), str(ROOT / f'figures/{name}')], check=True)
    plt.close(fig)


# Native full-flight traces: the first 27.54 s are the same powered/coast ascent.
fig, axs = plt.subplots(1, 2, figsize=(10.2, 3.7), layout='constrained')
calm = {}
for name in ['baseline', 'main10', 'main25_reference']:
    path = ROOT / ('inputs/reference/calm_booster.csv' if name == 'baseline' else f'results/native/{name}_calm.csv')
    a = np.genfromtxt(path, delimiter=',', names=True)
    apex = np.argmax(a['altitude_agl_m'])
    calm[name] = {'time_s': float(a['time_s'][-1]-a['time_s'][apex]),
                  'speed_fts': float(-a['vz_mps'][-1]/FT)}
    axs[0].plot(a['time_s']/60, a['altitude_agl_m']/FT/1000, color=COLORS[name], label=LABELS[name])
    axs[1].plot(-a['vz_mps'][apex:]/FT, a['altitude_agl_m'][apex:]/FT/1000, color=COLORS[name])
for ax in axs:
    ax.set_ylim(0, 16.2); ax.set_ylabel('Height above launch (1000 ft)'); ax.grid(alpha=.20)
axs[0].set(xlabel='Time since launch (min)', title='Native calm-wind full flights', xlim=(0, 11.7))
axs[1].set(xlabel='Downward speed (ft/s)', title='Descent speed varies with density', xlim=(0, 125))
axs[1].axvline(25, color='#5B5B5B', ls=':', lw=1)
axs[1].text(27, 10.3, '25 ft/s\ntarget', fontsize=9, color='#5B5B5B')
axs[0].legend(loc='upper right', fontsize=8.5, frameon=False)
save(fig, 'descent_comparison')

# The image is exported in an azimuthal-equidistant CRS centred at the pad.
request = json.loads((ROOT / 'inputs/imagery/request.json').read_text())
image_path = ROOT / 'inputs/imagery/urrg-ortho.jpg'
assert hashlib.sha256(image_path.read_bytes()).hexdigest() == request['imagery_sha256']
im = Image.open(image_path)
e = request['response']['extent']
for key, expected in [('Central_Meridian', -77.19029501648315), ('Latitude_Of_Origin', 42.70416776971639)]:
    match = re.search(r'PARAMETER\["'+key+r'",([-0-9.]+)\]', e['spatialReference']['wkt'])
    assert match and abs(float(match.group(1))-expected) < 1e-9
bounds = [e[k]/1000 for k in ['xmin', 'xmax', 'ymin', 'ymax']]
assert im.size == (request['response']['width'], request['response']['height'])
extent = 5.0
assert bounds[0] <= -extent and bounds[1] >= extent and bounds[2] <= -extent and bounds[3] >= extent
angle = np.linspace(0, 2*np.pi, 361)
map_audits = {}


def footprint(panels, filename):
    fig, axes = plt.subplots(1, 3, figsize=(11.4, 4.15), sharex=True, sharey=True)
    fig.subplots_adjust(left=.065, right=.99, bottom=.21, top=.90, wspace=.08)
    audit = []
    for ax, (variant, regime, title) in zip(axes, panels):
        group = [r for r in rows if r['variant'] == variant and r['regime'] == regime and r['outcome'] == 'complete']
        x = np.array([float(r['landing_east_m'])/1000 for r in group])
        y = np.array([float(r['landing_north_m'])/1000 for r in group])
        apx = np.array([float(r['apogee_east_m'])/1000 for r in group])
        apy = np.array([float(r['apogee_north_m'])/1000 for r in group])
        assert max(np.max(abs(x)), np.max(abs(y)), np.max(abs(apx)), np.max(abs(apy))) < extent
        q50, q95 = np.percentile(np.hypot(x, y), [50, 95])
        color = COLORS[variant]
        ax.imshow(im, extent=bounds, origin='upper', interpolation='bilinear', zorder=0)
        ax.axhspan(bounds[2], bounds[3], color='white', alpha=.27, zorder=1)
        ax.scatter(x, y, s=5, color=color, alpha=.60, lw=0, zorder=2)
        ax.scatter(apx, apy, s=5, marker='x', color='#7A0101', alpha=.4, lw=.6, zorder=3)
        for radius, style, width in [(q95, '-', 1.8), (q50, '--', 1.2)]:
            line, = ax.plot(radius*np.cos(angle), radius*np.sin(angle), ls=style, lw=width, color=color, zorder=4)
            line.set_path_effects([pe.Stroke(linewidth=width+1.5, foreground='white'), pe.Normal()])
        ax.plot(0, 0, '*', ms=10, color='#FFD166', markeredgecolor='black', mew=.6, zorder=6)
        ax.set(xlim=(-extent, extent), ylim=(-extent, extent), aspect='equal', xlabel='East of launch pad (km)',
               title=title+rf'\n$R_{{95}}={q95:.2f}$ km'.replace('\\n', '\n'))
        ax.set_xticks([-4, -2, 0, 2, 4]); ax.set_yticks([-4, -2, 0, 2, 4]); ax.grid(alpha=.20, color='white')
        ax.text(.95, .91, 'N', transform=ax.transAxes, ha='center', va='bottom', fontsize=9,
                bbox={'facecolor': 'white', 'edgecolor': 'none', 'alpha': .8, 'pad': 1.3})
        ax.annotate('', xy=(.95, .90), xytext=(.95, .77), xycoords='axes fraction',
                    arrowprops={'arrowstyle': '-|>', 'color': 'black', 'linewidth': 1})
        audit.append({'variant': variant, 'regime': regime, 'points': len(group), 'all_points_in_frame': True,
                      'r50_m': float(q50*1000), 'r95_m': float(q95*1000)})
    axes[0].set_ylabel('North of launch pad (km)')
    handles = [Line2D([], [], marker='*', ls='none', markerfacecolor='#FFD166', markeredgecolor='black', ms=9, label='Launch pad'),
               Line2D([], [], marker='x', ls='none', color='#7A0101', ms=5, label='Simulated apogees'),
               Line2D([], [], marker='o', ls='none', color='#08357E', ms=4, label='Landings'),
               Line2D([], [], color='#5B5B5B', lw=1.7, label=r'95\% radius'),
               Line2D([], [], color='#5B5B5B', ls='--', lw=1.2, label=r'50\% radius')]
    fig.legend(handles=handles, loc='lower center', bbox_to_anchor=(.52, .005), ncol=5, frameon=False, fontsize=9)
    save(fig, filename)
    map_audits[filename] = audit


footprint([('main10', regime, f'{speed} mph mean wind at 10 m') for regime, speed in
           [('light', 5), ('moderate', 10), ('breezy', 15)]], 'main10_footprints')
footprint([('baseline', 'moderate', 'Drogue + 8.01 ft main'),
           ('main10', 'moderate', '10 ft main at apogee'),
           ('main25_reference', 'moderate', '25 ft/s reference at apogee')], 'paired_footprints')

macros = []
def command(name, value):
    macros.append('\\newcommand{\\'+name+'}{'+str(value)+'}')
command('BoosterMass', f'{s["configuration"]["mass_kg"]:.2f}')
command('GroundDensity', f'{s["configuration"]["ground_density_kg_m3"]:.4f}')
command('TenSpeed', f'{s["configuration"]["variants"]["main10"]["ground_terminal_fts"]:.1f}')
command('RefDiameter', f'{s["configuration"]["variants"]["main25_reference"]["diameter_m"]/FT:.2f}')
command('ApogeeFt', f'{s["nominal"]["main10"]["apogee_agl_m"]/FT:,.0f}')
for name, prefix in [('baseline', 'Base'), ('main10', 'Ten'), ('main25_reference', 'Ref')]:
    command(prefix+'DescentMin', f'{calm[name]["time_s"]/60:.2f}')
    command(prefix+'Touchdown', f'{calm[name]["speed_fts"]:.1f}')
    for regime, label in [('light', 'Light'), ('moderate', 'Moderate'), ('breezy', 'Breezy')]:
        stat = s['statistics'][name][regime]
        command(prefix+label+'Median', f'{stat["pad_radius_m"]["p50"]/1000:.2f}')
        command(prefix+label+'Upper', f'{stat["pad_radius_m"]["p95"]/1000:.2f}')
command('DriftFactor', f'{s["statistics"]["main10"]["moderate"]["pad_radius_m"]["p95"]/s["statistics"]["baseline"]["moderate"]["pad_radius_m"]["p95"]:.1f}')
command('NativeChecks', v['attempts']); command('NativeComplete', v['complete_native_flights'])
command('NativeError', f'{v["maximum_landing_position_difference_m"]:.2f}')
command('NativeTimeError', f'{v["maximum_landing_time_difference_s"]:.3f}')
(ROOT / 'docs/slides/results.tex').write_text('\n'.join(macros)+'\n')
(ROOT / 'results/map-audit.json').write_text(json.dumps({'imagery_sha256': request['imagery_sha256'],
    'image_request': 'inputs/imagery/request.json', 'projection': 'WGS84 azimuthal equidistant centered on URRG pad',
    'display_half_width_km': extent, 'coordinate_origin': 'launch pad', 'maps': map_audits}, indent=2)+'\n')
print('Generated LaTeX figures and both satellite footprint comparisons.')
