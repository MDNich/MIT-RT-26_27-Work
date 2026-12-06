"""Two satellite dispersion PDFs, Matplotlib PGF + pdfLaTeX, miles and ft/s."""
from pathlib import Path
import argparse
import collections
import csv
import hashlib
import json
import math
import re
import subprocess
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use('pgf')
matplotlib.rcParams.update({
    'pgf.texsystem': 'pdflatex', 'text.usetex': True, 'pgf.rcfonts': False,
    'font.family': 'serif', 'font.serif': ['Latin Modern Roman'], 'font.size': 12,
    'pgf.preamble': r'\usepackage[T1]{fontenc}\usepackage{lmodern}',
    'axes.labelsize': 14, 'axes.titlesize': 15,
})
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--mean',type=int,choices=[20,25],required=True)
args=parser.parse_args()
MEAN=args.mean
OUT=ROOT/f'scenarios/{MEAN}fts'
site=json.loads((ROOT/'inputs/far-launch/site.json').read_text())
for directory in ['figures','results']:(OUT/directory).mkdir(parents=True,exist_ok=True)
MI = 1609.344
FT = .3048
rows = [json.loads(line) for line in (OUT/'results/landing-results.jsonl').read_text().splitlines()]
assert len(rows) == 400
assert len({(r['stage'],r['case_id']) for r in rows}) == 400
groups = {stage:[r for r in rows if r['stage']==stage and r['outcome']=='complete']
          for stage in ['Booster', 'Sustainer']}
assert all(len(g)==200 for g in groups.values()), 'Do not publish a filtered wind population'
# Common scale for all four plots, including every apogee and landing.
allrows=[json.loads(line) for m in [20,25]
         for line in (ROOT/f'scenarios/{m}fts/results/landing-results.jsonl').read_text().splitlines()]
maximum=max(abs(r[k])/MI for r in allrows
            for k in ['landing_east_m','landing_north_m','apogee_east_m','apogee_north_m'])
maximum=max(maximum,max(np.percentile([math.hypot(r['landing_east_m'],r['landing_north_m'])/MI
    for r in allrows if r['stage']==stage and r['regime']==f'mean{mean}fts'],95)
    for mean in [20,25] for stage in ['Booster','Sustainer']))
extent=max(3,math.ceil(maximum*1.06))
imagery=ROOT/'inputs/far-launch/imagery'
request = json.loads((imagery/'request.json').read_text())
image_path = imagery/'far-ortho.jpg'
assert hashlib.sha256(image_path.read_bytes()).hexdigest() == request['imagery_sha256']
im = Image.open(image_path)
e = request['response']['extent']
for key, expected in [('Central_Meridian', site['longitude']),
                      ('Latitude_Of_Origin', site['latitude'])]:
    match = re.search(r'PARAMETER\["'+key+r'",([-0-9.]+)\]',e['spatialReference']['wkt'])
    assert match and abs(float(match.group(1))-expected)<1e-9
bounds = [e[k]/MI for k in ['xmin','xmax','ymin','ymax']]
assert bounds[0] <= -extent and bounds[1] >= extent and bounds[2] <= -extent and bounds[3] >= extent, f'Need imagery to +/-{extent} miles'
assert im.size == (request['response']['width'], request['response']['height'])
summary = {'attempts':200, 'nominal_reference_mean_fts':MEAN,
           'reference_height_miles':10/MI, 'wind_shear_cap_height_miles':4876.8/MI,
           'temporal_turbulence_fts':0, 'map_half_width_miles':extent,
           'coordinate_origin':site,
           'imagery_sha256':request['imagery_sha256'], 'stages':{}}
summary.update(map_only_relocation=False, rocket='Iris iteration 6',
               simulation_source='New full-flight simulations using iteration 6 FAR launch conditions',
               latitude=site['latitude'],longitude=site['longitude'])
angle = np.linspace(0,2*np.pi,721)
for stage in ['Booster','Sustainer']:
    group = groups[stage]
    allgroup = [r for r in rows if r['stage']==stage]
    assert len(allgroup)==200
    x = np.array([r['landing_east_m']/MI for r in group]); y = np.array([r['landing_north_m']/MI for r in group])
    apx = np.array([r['apogee_east_m']/MI for r in group]); apy = np.array([r['apogee_north_m']/MI for r in group])
    q50,q95 = np.percentile(np.hypot(x,y),[50,95])
    speed = np.mean([r['wind10_mps']/FT for r in group])
    aborted = len(allgroup)-len(group)
    expected = ['Boost Main Parachute'] if stage=='Booster' else ['Sus Drogue Parachute','Sus Main Parachute']
    for r in group:
        assert r['deployments']==expected
        assert any(e['type']=='STAGE_SEPARATION' for e in r['native_events'])
        assert any(e['type']=='GROUND_HIT' for e in r['recovery_events'])
        assert not any(e['type']=='SIM_ABORT' for e in r['native_events'])
        assert r['landing_time_s']>r['apogee_time_s']>0
        assert r['landing_vertical_mps']>0
        if stage=='Sustainer':
            assert sum(e['type']=='IGNITION' for e in r['native_events'])==2
    reasons = collections.Counter(e['data'] for r in allgroup if r['outcome']!='complete'
                                  for e in r['native_events'] if e['type']=='SIM_ABORT')
    stat = {'complete':len(group),'excluded':aborted,'r50_miles':float(q50),'r95_miles':float(q95),
            'maximum_pad_radius_miles':float(np.max(np.hypot(x,y))),
            'completed_mean_reference_wind_fts':float(speed),
            'median_vertical_touchdown_fts':float(np.median([r['landing_vertical_mps']/FT for r in group])),
            'median_apogee_agl_miles':float(np.median([r['apogee_agl_m']/MI for r in group])),
            'median_descent_minutes':float(np.median([(r['landing_time_s']-r['apogee_time_s'])/60 for r in group])),
            'native_coasting_tumble_count':sum(any(e['type']=='TUMBLE' for e in r['native_events']) for r in group),
            'all_points_in_frame':True,'abort_reasons':dict(reasons)}
    summary['stages'][stage] = stat
    color = '#08357E' if stage=='Booster' else '#38761D'
    fig = plt.figure(figsize=(8,9.5))
    ax = fig.add_axes([.115,.215,.81,.682])
    ax.imshow(im,extent=bounds,origin='upper',interpolation='bilinear',zorder=0)
    ax.axhspan(bounds[2],bounds[3],color='white',alpha=.22,zorder=1)
    ax.scatter(apx,apy,s=9,marker='x',color='#7A0101',alpha=.48,lw=.65,zorder=2)
    ax.scatter(x,y,s=21,color='#FF7F0E',alpha=1,edgecolors='#663300',linewidths=.3,zorder=3)
    for radius,style,lw in [(q95,'-',2.0),(q50,'--',1.5)]:
        line, = ax.plot(radius*np.cos(angle),radius*np.sin(angle),color=color,ls=style,lw=lw,zorder=4)
        line.set_path_effects([pe.Stroke(linewidth=lw+1.5,foreground='white'),pe.Normal()])
    ax.plot(0,0,'*',ms=15,color='#FFD166',markeredgecolor='black',mew=.8,zorder=6)
    ax.set(xlim=(-extent,extent),ylim=(-extent,extent),aspect='equal',
           xlabel='East of FAR launch pad (miles)',
           ylabel='North of FAR launch pad (miles)')
    ticks = np.arange(-extent,extent+1,max(1,math.ceil(extent/4)))
    ax.set_xticks(ticks);ax.set_yticks(ticks);ax.grid(color='white',alpha=.28)
    ax.text(.035,.965,rf'$R_{{95}}={q95:.2f}$ miles'+'\n'+rf'$R_{{50}}={q50:.2f}$ miles',
            transform=ax.transAxes,ha='left',va='top',fontsize=13,
            bbox={'facecolor':'white','alpha':.9,'edgecolor':'none','pad':5},zorder=7)
    ax.text(.95,.94,'N',transform=ax.transAxes,ha='center',va='bottom',fontsize=12,
            bbox={'facecolor':'white','alpha':.85,'edgecolor':'none','pad':2},zorder=7)
    ax.annotate('',xy=(.95,.93),xytext=(.95,.82),xycoords='axes fraction',
                arrowprops={'arrowstyle':'-|>','color':'black','linewidth':1.3})
    subtitle = 'main at apogee, no drogue' if stage=='Booster' else 'drogue at apogee, main at 0.284 miles AGL'
    fig.text(.52,.965,f'Iris 6 {stage.lower()}: {subtitle}',ha='center',va='top',fontsize=16,color='#08357E')
    fig.text(.52,.933,f'FAR; nominal mean reference wind: {MEAN} ft/s',ha='center',va='top',fontsize=14)
    handles = [Line2D([],[],marker='*',ls='none',markerfacecolor='#FFD166',markeredgecolor='black',ms=11,label='Launch pad'),
               Line2D([],[],marker='x',ls='none',color='#7A0101',ms=6,label='Apogees'),
               Line2D([],[],marker='o',ls='none',markerfacecolor='#FF7F0E',markeredgecolor='#663300',markeredgewidth=.4,ms=6,label='Landings'),
               Line2D([],[],color=color,lw=2,label=r'95\% radius'),
               Line2D([],[],color=color,ls='--',lw=1.5,label=r'50\% radius')]
    fig.legend(handles=handles,loc='center',bbox_to_anchor=(.52,.145),ncol=5,frameon=False,fontsize=10,handlelength=1.9,columnspacing=1.2)
    fig.text(.52,.106,rf'{len(group):,} / 200 landings; all wind draws retained. $R_{{95}}$ measured from launch.',
             ha='center',va='top',fontsize=10.5)
    fig.text(.52,.083,rf'Native ascent + validated recovery integration; sampled mean wind {speed:.2f} ft/s.',
             ha='center',va='top',fontsize=10.5)
    recovery_note = (rf"{stat['native_coasting_tumble_count']:,} modeled coasting-tumble trajectories included; successful deployment assumed."
                     if stat['native_coasting_tumble_count'] else 'Successful deployment assumed; no modeled coasting tumbles in this stage.')
    fig.text(.52,.060,recovery_note,
             ha='center',va='top',fontsize=9.5)
    fig.text(.52,.040,'Reference: 0.0062 miles AGL; fixed wind profiles, no gusts; ground at pad height.',
             ha='center',va='top',fontsize=9.5)
    fig.text(.52,.019,'FAR imagery: USDA / USGS The National Map. Launch pad: '+site['mgrs_spaced']+'.',
             ha='center',va='top',fontsize=8.8)
    name=f'iris6-{stage.lower()}-dispersion-{MEAN}fts-far'
    fig.savefig(OUT/f'figures/{name}.pgf', dpi=300)
    fig.savefig(OUT/f'figures/{name}.pdf', dpi=300)
    subprocess.run(['pdftoppm','-scale-to','2000','-png','-singlefile',str(OUT/f'figures/{name}.pdf'),str(OUT/f'figures/{name}')],check=True)
    plt.close(fig)
    with (OUT/f'results/{stage.lower()}-landings-imperial.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(['case_id','wind_reference_fts','apogee_east_miles','apogee_north_miles','apogee_agl_miles','landing_east_miles','landing_north_miles','pad_radius_miles','vertical_touchdown_fts'])
        for r in group:w.writerow([r['case_id'],r['wind10_mps']/FT,r['apogee_east_m']/MI,r['apogee_north_m']/MI,r['apogee_agl_m']/MI,r['landing_east_m']/MI,r['landing_north_m']/MI,math.hypot(r['landing_east_m'],r['landing_north_m'])/MI,r['landing_vertical_mps']/FT])
(OUT/'results/summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
