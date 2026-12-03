"""All plots use Matplotlib PGF + real pdfLaTeX and Latin Modern serif."""
from pathlib import Path
import json
import subprocess
import numpy as np
import matplotlib
matplotlib.use('pgf')
matplotlib.rcParams.update({
    'pgf.texsystem':'pdflatex', 'text.usetex':True, 'pgf.rcfonts':False,
    'font.family':'serif', 'font.serif':['Latin Modern Roman'], 'font.size':10,
    'pgf.preamble':r'\usepackage[T1]{fontenc}\usepackage{lmodern}',
    'axes.spines.top':False, 'axes.spines.right':False, 'axes.grid':True,
    'grid.alpha':.20, 'grid.linewidth':.5, 'legend.frameon':False,
    'axes.labelsize':11, 'axes.titlesize':12, 'lines.linewidth':1.8,
})
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[1]
COLORS = ['#08357E','#38761D','#FF7F0E']
GRAY = '#5B5B5B'
RED = '#7A0101'
FT = .3048
summary = json.loads((ROOT/'results/summary.json').read_text())
data = np.genfromtxt(ROOT/'results/ensemble.csv', delimiter=',', names=True, dtype=None, encoding='utf8')


def save(fig, name):
    fig.savefig(ROOT/f'figures/{name}.pgf', bbox_inches='tight')
    fig.savefig(ROOT/f'figures/{name}.pdf', bbox_inches='tight')
    # PNG is rendered from the identical LaTeX PDF, never a second plot backend.
    subprocess.run(['pdftoppm','-scale-to','1800','-png','-singlefile',
                    str(ROOT/f'figures/{name}.pdf'), str(ROOT/f'figures/{name}')],check=True)
    plt.close(fig)


def select(regime, model='ork_geometry'):
    return data[(data['regime']==regime) & (data['model']==model)]


fig, axs = plt.subplots(1,2,figsize=(9.4,3.5),layout='constrained')
for model, label, color in [('ork_geometry','ORK geometry + specified main',COLORS[0]),('target_100_25',r'100/25 ft/s estimate',COLORS[2])]:
    r = np.genfromtxt(ROOT/f'results/nominal_{model}.csv',delimiter=',',names=True)
    axs[0].plot(r['time_s'],r['height_m']/FT/1000,label=label,color=color)
    axs[1].plot(-r['vz_mps']/FT,r['height_m']/FT/1000,label=label,color=color)
for ax in axs:
    ax.axhline(1.5,color=GRAY,linestyle=':',linewidth=1)
    ax.set_ylabel(r'Height AGL (1000 ft)')
    ax.set_ylim(0,16.5)
axs[0].set_xlabel(r'Time since apogee (s)')
axs[1].set_xlabel(r'Downward velocity (ft/s)')
axs[0].legend(loc='upper right',fontsize=8)
axs[0].set_title('Calm-wind descent')
axs[1].set_title('Density changes descent speed')
axs[1].text(90,2.0,r'Main at 1500 ft',fontsize=9,ha='center',color=GRAY)
save(fig,'descent')

fig, axs = plt.subplots(1,2,figsize=(8.6,3.3),layout='constrained')
for i,(regime,mean) in enumerate([('light',5),('moderate',10),('breezy',15)]):
    r=select(regime)
    h=np.linspace(0,16000,101)
    f=np.clip((h*FT-10)/(16000*FT-10),0,1)
    speeds=r['wind10_mps'][:,None]/.44704*(1+(r['aloft_gain'][:,None]-1)*f)
    p10,p50,p90=np.percentile(speeds,[10,50,90],axis=0)
    axs[0].fill_betweenx(h/1000,p10,p90,color=COLORS[i],alpha=.10)
    axs[0].plot(p50,h/1000,color=COLORS[i],label=rf'{mean} mph mean at 10 m')
    v=np.linspace(0,40,301);scale=mean/(np.sqrt(np.pi)/2)
    axs[1].plot(v,2*v/scale**2*np.exp(-(v/scale)**2),color=COLORS[i])
axs[0].set(xlabel='Wind speed (mph)',ylabel=r'Height AGL (1000 ft)',title=r'Profiles: median and 10--90\% range')
axs[0].legend(fontsize=8,loc='upper right')
axs[1].set(xlabel='10 m wind speed (mph)',ylabel=r'Probability density (mph$^{-1}$)',title='Assumed Weibull strength distribution')
save(fig,'wind_scenarios')

fig,axs=plt.subplots(1,3,figsize=(10.8,3.7),layout='constrained',sharex=True,sharey=True)
phi=np.linspace(0,2*np.pi,361)
for i,(regime,mean) in enumerate([('light',5),('moderate',10),('breezy',15)]):
    ax=axs[i];r=select(regime);q50,q95=np.percentile(r['radius_m'],[50,95])/1000
    ax.scatter(r['east_m']/1000,r['north_m']/1000,s=2.2,alpha=.27,color=COLORS[i],linewidths=0)
    ax.plot(q95*np.cos(phi),q95*np.sin(phi),color=COLORS[i],lw=1.5,label=r'95\% radius')
    ax.plot(q50*np.cos(phi),q50*np.sin(phi),color=COLORS[i],ls='--',lw=1,label=r'50\% radius')
    ax.plot(0,0,'+',color='black',ms=7)
    ax.set(xlim=(-5.7,5.7),ylim=(-5.7,5.7),aspect='equal',xlabel='East of apogee (km)',
           title=rf'{mean} mph mean; $R_{{95}}={q95:.2f}$ km')
    ax.set_xticks([-4,-2,0,2,4]);ax.set_yticks([-4,-2,0,2,4])
axs[0].set_ylabel('North of apogee (km)')
axs[0].legend(loc='lower left',fontsize=8)
save(fig,'landing_dispersion')

fig,axs=plt.subplots(1,2,figsize=(9.4,3.55),layout='constrained')
for i,(regime,mean) in enumerate([('light',5),('moderate',10),('breezy',15)]):
    for model,ls in [('ork_geometry','-'),('target_100_25','--')]:
        r=np.sort(select(regime,model)['radius_m']/1000)
        axs[0].plot(r,np.arange(1,len(r)+1)/len(r)*100,color=COLORS[i],ls=ls,
                    label=f'{mean} mph mean' if model=='ork_geometry' else None)
axs[0].set(xlabel='Landing distance from apogee (km)',ylabel=r'Cumulative fraction (\%)',ylim=(0,100),xlim=(0,5.5),title='Hardware vs. 100/25 ft/s estimate')
axs[0].axhline(95,color=GRAY,lw=.8,ls=':')
axs[0].legend(fontsize=9,loc='lower right')
axs[0].text(2.45,36,'Solid: ORK geometry\nDashed: speed estimate',fontsize=9)
s=np.genfromtxt(ROOT/'results/main_altitude_sensitivity.csv',delimiter=',',names=True,dtype=None,encoding='utf8')
for model,color,label in [('ork_geometry',COLORS[0],'ORK geometry'),('target_100_25',COLORS[2],'100/25 ft/s estimate')]:
    r=s[s['model']==model]
    axs[1].plot(r['main_agl_ft'],r['radius_p95_m']/1000,'o-',color=color,label=label)
axs[1].axvline(1500,color=GRAY,lw=.8,ls=':')
axs[1].set(xlabel='Main deployment altitude (ft AGL)',ylabel=r'95\% drift radius (km)',title='Main-altitude sensitivity: 10 mph mean')
axs[1].legend(fontsize=9,loc='upper left')
save(fig,'drift_sensitivity')

# Values consumed by the Beamer source; no hand-transcribed simulation results.
out=[]
def macro(name,value):out.append('\\newcommand{\\'+name+'}{'+str(value)+'}')
macro('BoosterMass',f'{summary["mass_kg"]:.2f}')
macro('MainDiameter',f'{summary["main_diameter_ft"]:.2f}')
macro('DrogueDiameter',f'{summary["drogue_diameter_in"]:.2f}')
macro('DrogueCd',f'{summary["drogue_cd"]:.2f}')
macro('LandingSpeed',f'{summary["predicted_equilibrium_combined_main_ground_fts"]:.1f}')
macro('DrogueSpeed',f'{summary["predicted_equilibrium_drogue_ground_fts"]:.1f}')
macro('EquivalentDiameter',f'{summary["main_equivalent_diameter_for_25fts_fixed_mass_ft"]:.2f}')
macro('DescentDifference',f'{summary["nominal"]["ork_geometry"]["descent_time_s"]-summary["nominal"]["target_100_25"]["descent_time_s"]:.0f}')
ratio=summary['ensemble_statistics']['moderate/ork_geometry']['radius_m']['p95']/summary['ensemble_statistics']['moderate/target_100_25']['radius_m']['p95']-1
macro('DriftDifferencePercent',f'{ratio*100:.0f}')
for key,prefix in [('ork_geometry','Hardware'),('target_100_25','Estimate')]:
    nominal=summary['nominal'][key]
    macro(prefix+'Time',f'{nominal["descent_time_s"]:.1f}')
    macro(prefix+'MainTime',f'{nominal["main_duration_s"]:.1f}')
for regime,prefix in [('light','Light'),('moderate','Moderate'),('breezy','Breezy')]:
    for model,label in [('ork_geometry','Hardware'),('target_100_25','Estimate')]:
        r=summary['ensemble_statistics'][f'{regime}/{model}']['radius_m']
        for q,suffix in [('p50','Median'),('p95','Upper')]:macro(prefix+label+suffix,f'{r[q]/1000:.2f}')
v=summary['verification']
macro('NativeTimeError',f'{100*abs(v["native_openrocket_reference"]["time_relative_error"]):.3f}')
macro('NativeSpeedError',f'{abs(v["native_openrocket_reference"]["landing_vertical_speed_difference_mps"]):.4f}')
macro('ConvergencePosition',f'{max(v[f"{m}_dt_0.05_vs_0.0125"]["max_landing_position_difference_m"] for m in ["ork_geometry","target_100_25"])*1000:.1f}')
lo,hi=v['moderate_ork_p95_bootstrap_95pct_interval_m']
macro('BootstrapLow',f'{lo/1000:.2f}');macro('BootstrapHigh',f'{hi/1000:.2f}')
(ROOT/'docs/slides/results.tex').write_text('\n'.join(out)+'\n')
print('Generated four PDF/PGF figures and PNG renders using',matplotlib.get_backend())
