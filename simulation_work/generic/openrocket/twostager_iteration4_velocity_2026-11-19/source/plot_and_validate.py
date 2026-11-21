"""Check native velocity exports; render every figure through PGF and pdfLaTeX."""
from pathlib import Path
import hashlib
import json
import os
import subprocess

import numpy as np
import pandas as pd
import matplotlib

os.environ['PATH'] = '/Library/TeX/texbin:' + os.environ['PATH']
matplotlib.use('pgf')
matplotlib.rcParams.update({
    'text.usetex': True,
    'pgf.texsystem': 'pdflatex',
    'pgf.rcfonts': False,
    'pgf.preamble': r'\usepackage[T1]{fontenc}\usepackage{lmodern}\usepackage{amsmath}',
    'font.family': 'serif',
    'font.size': 11,
    'axes.titlesize': 13,
    'axes.labelsize': 11,
    'xtick.labelsize': 10,
    'ytick.labelsize': 10,
    'axes.spines.top': False,
    'axes.spines.right': False,
    'axes.edgecolor': '#455463',
    'text.color': '#203040',
    'axes.labelcolor': '#203040',
    'xtick.color': '#455463',
    'ytick.color': '#455463',
    'grid.color': '#dce2e7',
    'grid.linewidth': .6,
    'axes.axisbelow': True,
    'path.simplify': True,
    'path.simplify_threshold': .05,
})
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / 'results'
PLOTS = ROOT / 'plots'
COLORS = {'on': '#007b83', 'off': '#c34d25'}
LABELS = {'on': 'Drogue + main', 'off': 'No parachute deployment'}
STYLES = {'on': '-', 'off': '--'}
manifest = json.loads((ROOT/'manifest.json').read_text())
events = pd.read_csv(RESULTS/'events.csv', keep_default_na=False)
summary = pd.read_csv(RESULTS/'native_summary.csv')
loaded = {}
verification = {}

def case_id(wind, chute):
    return f'wind_{wind:02d}_fts_parachute_{chute}'

def event_time(key, event, source=None):
    subset = events[(events.case_id == key) & (events.branch == 'Sustainer') & (events.event == event)]
    if source is not None:
        subset = subset[subset.source == source]
    return float(subset.time_s.iloc[0])

for case in manifest['cases']:
    key = case['id']
    df = pd.read_csv(RESULTS/f'{key}.csv')
    assert np.isfinite(df.to_numpy()).all(), key
    assert df.time_s.iloc[0] == 0 and np.all(np.diff(df.time_s) >= 0), key
    total_error = float(np.max(np.abs(df.total_velocity_mps - np.sqrt(df.lateral_velocity_mps**2 + df.vertical_velocity_mps**2))))
    lateral_error = float(np.max(np.abs(df.lateral_velocity_mps - np.hypot(df.east_velocity_mps, df.north_velocity_mps))))
    assert total_error < 1e-7 and lateral_error < 1e-7, key
    for v in ['total', 'lateral', 'vertical']:
        assert np.max(np.abs(df[f'{v}_velocity_mps'] / .3048 - df[f'{v}_velocity_fts'])) < 1e-7
    ev = events[(events.case_id == key) & (events.branch == 'Sustainer')]
    assert (ev.event == 'GROUND_HIT').sum() == 1
    assert (ev.event == 'STAGE_SEPARATION').sum() == 1
    assert (ev.event == 'IGNITION').sum() == 2
    assert not ev.event.isin(['EXCEPTION', 'SIM_ABORT', 'TUMBLE']).any(), ev.to_string()
    assert (ev.event == 'RECOVERY_DEVICE_DEPLOYMENT').sum() == (2 if case['parachute'] == 'on' else 0)
    assert abs(df.time_s.iloc[-1] - event_time(key, 'GROUND_HIT')) < .01
    assert abs(df.altitude_agl_m.iloc[-1]) < 2
    verification[key] = {
        'samples': len(df), 'total_speed_identity_max_error_mps': total_error,
        'lateral_speed_identity_max_error_mps': lateral_error,
        'native_time_step_median_s': float(np.median(np.diff(df.time_s))),
        'last_altitude_agl_m': float(df.altitude_agl_m.iloc[-1]),
        'separation_s': event_time(key, 'STAGE_SEPARATION'),
        'apogee_event_s': event_time(key, 'APOGEE'),
        'apogee_sample_s': float(df.loc[df.altitude_agl_m.idxmax(), 'time_s']),
        'apogee_ft': float(df.altitude_agl_m.max() / .3048),
        'max_total_fts': float(df.total_velocity_fts.max()),
        'max_lateral_fts': float(df.lateral_velocity_fts.max()),
        'max_lateral_time_s': float(df.loc[df.lateral_velocity_fts.idxmax(), 'time_s']),
        'landing_total_fts': float(df.total_velocity_fts.iloc[-1]),
        'landing_lateral_fts': float(df.lateral_velocity_fts.iloc[-1]),
        'landing_vertical_fts': float(df.vertical_velocity_fts.iloc[-1]),
        'landing_time_s': float(df.time_s.iloc[-1]),
    }
    if case['parachute'] == 'on':
        verification[key]['drogue_s'] = event_time(key, 'RECOVERY_DEVICE_DEPLOYMENT', 'S_Drogue')
        verification[key]['main_s'] = event_time(key, 'RECOVERY_DEVICE_DEPLOYMENT', 'S_MainParachute')
    loaded[key] = df

for wind in [0, 30]:
    off = loaded[case_id(wind, 'off')]
    on = loaded[case_id(wind, 'on')]
    deployment = verification[case_id(wind,'on')]['drogue_s']
    a = off[off.time_s < deployment - .01].reset_index(drop=True)
    b = on[on.time_s < deployment - .01].reset_index(drop=True)
    assert len(a) == len(b)
    assert np.allclose(a, b, rtol=0, atol=1e-8), 'Trajectories differ before deployment'
assert np.ptp(summary.launch_mass_kg) < 1e-8
assert np.ptp(summary.landing_mass_kg) < 1e-8
assert hashlib.sha256(Path(manifest['source_path']).read_bytes()).hexdigest() == manifest['source_sha256']
for name, digest in manifest['input_sha256'].items():
    assert hashlib.sha256((ROOT/'inputs'/name).read_bytes()).hexdigest() == digest
(RESULTS/'verification.json').write_text(json.dumps({'passed': True, 'unchanged_original': True, 'matching_predeployment_trajectories': True, 'cases': verification}, indent=2)+'\n')

combined = pd.concat([df.assign(case_id=key, wind_fts=int(key.split('_')[1]), parachutes_enabled=key.endswith('_on')) for key, df in loaded.items()], ignore_index=True)
cols = ['case_id','wind_fts','parachutes_enabled'] + list(next(iter(loaded.values())).columns)
combined[cols].to_csv(RESULTS/'all_four_cases.csv', index=False, float_format='%.12g')

def save(fig, name):
    fig.savefig(PLOTS/f'{name}.pgf')
    fig.savefig(PLOTS/f'{name}.pdf')
    subprocess.run(['pdftoppm','-singlefile','-r','160','-png',str(PLOTS/f'{name}.pdf'),str(PLOTS/name)], check=True)
    plt.close(fig)

handles = [Line2D([0],[0],color=COLORS[c],ls=STYLES[c],lw=2,label=LABELS[c]) for c in ['on','off']]
fig, axes = plt.subplots(3,2,figsize=(12.4,9.5),sharex='col')
fig.subplots_adjust(left=.085,right=.975,bottom=.10,top=.84,hspace=.22,wspace=.22)
fig.suptitle(r'Iteration 4: sustainer velocity from launch to landing', y=.968, fontsize=18)
fig.text(.5,.929,r'O5559 booster / N3842 sustainer $\quad\vert\quad$ Native OpenRocket MIT v6.6',ha='center',fontsize=11)
fig.legend(handles=handles,loc='upper center',bbox_to_anchor=(.5,.913),ncol=2,frameon=False)
fields = [('total_velocity_fts',r'Total speed (ft/s)'),('lateral_velocity_fts',r'Lateral speed (ft/s)'),('vertical_velocity_fts',r'Vertical velocity (ft/s)')]
for j,wind in enumerate([0,30]):
    axes[0,j].set_title('No wind' if wind == 0 else r'Steady 30 ft/s wind',pad=9)
    for i,(field,label) in enumerate(fields):
        ax=axes[i,j]
        for c in ['on','off']:
            df=loaded[case_id(wind,c)]
            ax.plot(df.time_s,df[field],color=COLORS[c],ls=STYLES[c],lw=1.7)
            ax.plot(df.time_s.iloc[-1],df[field].iloc[-1],marker='o',ms=4,color=COLORS[c])
        ax.grid(True)
        ax.set_ylabel(label)
        ax.axhline(0,color='#8996a1',lw=.65)
        if i == 1 and wind == 30:
            ax.axhline(30,color='#647585',ls=':',lw=1.2)
        ax.set_xlim(left=0)
    axes[-1,j].set_xlabel(r'Time since booster ignition (s)')
fig.text(.5,.035,r'Ground-relative velocities; lateral $=\sqrt{v_E^2+v_N^2}$; vertical positive upward. Dots mark landing.',ha='center',fontsize=10)
save(fig,'sustainer_velocity_profiles')

fig, axes = plt.subplots(1,2,figsize=(12.4,5.7))
fig.subplots_adjust(left=.075,right=.975,bottom=.18,top=.73,wspace=.24)
fig.suptitle(r'30 ft/s wind: sustainer lateral velocity',y=.958,fontsize=18)
fig.text(.5,.895,r'Steady, uniform wind from east; modeled vertical launch guide retained',ha='center',fontsize=11)
fig.legend(handles=handles+[Line2D([0],[0],color='#647585',ls=':',label='Wind speed: 30 ft/s')],loc='upper center',bbox_to_anchor=(.5,.86),ncol=3,frameon=False)
for ax in axes:
    for c in ['on','off']:
        df = loaded[case_id(30,c)]
        ax.plot(df.time_s,df.lateral_velocity_fts,color=COLORS[c],ls=STYLES[c],lw=1.8)
        ax.plot(df.time_s.iloc[-1],df.lateral_velocity_fts.iloc[-1],marker='o',ms=4,color=COLORS[c])
    ax.axhline(30,color='#647585',ls=':',lw=1.2)
    ax.grid(True)
    ax.set_xlabel(r'Time since booster ignition (s)')
    ax.set_ylabel(r'Lateral speed (ft/s)')
    ax.set_xlim(left=0)
axes[0].set_title('Full flight')
axes[1].set_title('Ascent and early descent')
axes[1].set_xlim(0,150)
key=case_id(30,'on')
peak=verification[key]
axes[1].plot(peak['max_lateral_time_s'],peak['max_lateral_fts'],'o',color=COLORS['on'],ms=5)
axes[1].annotate(f"Peak {peak['max_lateral_fts']:.1f} ft/s",xy=(peak['max_lateral_time_s'],peak['max_lateral_fts']),xytext=(12,-25),textcoords='offset points',fontsize=10,arrowprops={'arrowstyle':'-','color':'#455463'})
fig.text(.5,.055,r'This is the specified high-wind case, not a bound over wind shear, gusts, launch tilt, or flight failures.',ha='center',fontsize=10)
save(fig,'lateral_velocity_30fts')

print(summary.to_string(index=False))
print(json.dumps(verification,indent=2))
print('Validation passed; figures compiled by pdfLaTeX; PNGs rasterized from those PDFs.')
