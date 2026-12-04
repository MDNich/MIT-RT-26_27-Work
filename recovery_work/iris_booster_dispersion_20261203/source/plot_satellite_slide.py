"""Georeferenced URRG satellite-view overlay, from native full-flight endpoints.

The background is USGS/USDA aerial orthoimagery, not a generated image. ArcGIS
exports it directly into a WGS84 azimuthal-equidistant projection centered on
the launch pad, avoiding Web Mercator ground-scale errors.
"""
from pathlib import Path
import csv
import datetime
import hashlib
import json
import re
import subprocess
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use('pgf')
matplotlib.rcParams.update({
    'pgf.texsystem':'pdflatex','text.usetex':True,'pgf.rcfonts':False,
    'font.family':'serif','font.serif':['Latin Modern Roman'],'font.size':10,
    'pgf.preamble':r'\usepackage[T1]{fontenc}\usepackage{lmodern}',
    'axes.labelsize':11,'axes.titlesize':12,'legend.frameon':True,
    'axes.spines.top':False,'axes.spines.right':False,
})
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.lines import Line2D

ROOT=Path(__file__).resolve().parents[1]
rows=list(csv.DictReader((ROOT/'results/fullflight.csv').open()))
s=json.loads((ROOT/'results/fullflight-summary.json').read_text())
im=Image.open(ROOT/'inputs/imagery/urrg-ortho.jpg')
request=json.loads((ROOT/'inputs/imagery/request.json').read_text())
extent=request['response']['extent']
for key,value in [('Central_Meridian',-77.19029501648315),('Latitude_Of_Origin',42.70416776971639)]:
    match=re.search(r'PARAMETER\["'+key+r'",([-0-9.]+)\]',extent['spatialReference']['wkt'])
    assert match and abs(float(match.group(1))-value)<1e-9,'Basemap projection is not centered on the URRG pad'
assert hashlib.sha256((ROOT/'inputs/imagery/urrg-ortho.jpg').read_bytes()).hexdigest()==request['imagery_sha256']
assert im.size==(request['response']['width'],request['response']['height'])
bounds=[extent[k]/1000 for k in ['xmin','xmax','ymin','ymax']]
assert np.allclose(bounds,[-bounds[1],bounds[1],-bounds[1],bounds[1]],atol=1e-9)
colors=['#08357E','#38761D','#FF7F0E']
angle=np.linspace(0,2*np.pi,361)
fig,axs=plt.subplots(1,3,figsize=(11.2,4.4),layout='constrained',sharex=True,sharey=True)
complete=[r for r in rows if r['outcome']=='complete']
largest=max(np.hypot(float(r[f'{point}_east_m']),float(r[f'{point}_north_m']))
            for r in complete for point in ['landing','apogee'])/1000
extent_km=min(bounds[1],max(1.0,np.ceil((largest+.1)*2)/2))
assert largest<bounds[1],'Imagery must be expanded to contain every completed flight endpoint'
for i,(regime,mean) in enumerate([('light',5),('moderate',10),('breezy',15)]):
    ax=axs[i];r=[x for x in rows if x['regime']==regime and x['outcome']=='complete']
    x=np.array([float(v['landing_east_m'])/1000 for v in r]);y=np.array([float(v['landing_north_m'])/1000 for v in r])
    apx=np.array([float(v['apogee_east_m'])/1000 for v in r]);apy=np.array([float(v['apogee_north_m'])/1000 for v in r])
    q50,q95=np.percentile(np.hypot(x,y),[50,95])
    ax.imshow(im,extent=bounds,origin='upper',zorder=0,interpolation='bilinear')
    # A translucent white plot layer preserves field detail and contrast with
    # the user's dark CERN colors; it does not alter georeferencing.
    ax.axhspan(bounds[2],bounds[3],color='white',alpha=.28,zorder=1)
    ax.scatter(apx,apy,s=4,marker='x',color='#7A0101',alpha=.5,lw=.6,zorder=2)
    ax.scatter(x,y,s=5,color=colors[i],alpha=.65,lw=0,zorder=3)
    for q,ls,lw in [(q95,'-',1.7),(q50,'--',1.2)]:
        line,=ax.plot(q*np.cos(angle),q*np.sin(angle),color=colors[i],ls=ls,lw=lw,zorder=4)
        line.set_path_effects([pe.Stroke(linewidth=lw+1.5,foreground='white'),pe.Normal()])
    ax.plot(0,0,'*',ms=10,color='#FFD166',markeredgecolor='black',mew=.6,zorder=7)
    ax.set(xlim=(-extent_km,extent_km),ylim=(-extent_km,extent_km),aspect='equal',
           xlabel='East of launch pad (km)',title=rf'{mean} mph mean; $R_{{95}}={q95:.2f}$ km')
    ax.grid(alpha=.18,color='white',lw=.6)
    ax.text(.95,.91,'N',transform=ax.transAxes,ha='center',va='bottom',fontweight='bold',fontsize=9,
            bbox={'facecolor':'white','edgecolor':'none','alpha':.8,'pad':1.4})
    ax.annotate('',xy=(.95,.90),xytext=(.95,.77),xycoords='axes fraction',
                arrowprops={'arrowstyle':'-|>','color':'black','linewidth':1})
axs[0].set_ylabel('North of launch pad (km)')
legend=[Line2D([],[],marker='*',color='none',markerfacecolor='#FFD166',markeredgecolor='black',markersize=8,label='Launch pad'),
        Line2D([],[],marker='x',color='#7A0101',ls='none',ms=4,label='Apogees'),
        Line2D([],[],marker='o',color=colors[0],ls='none',ms=3,label='Landings'),
        Line2D([],[],color=colors[0],lw=1.7,label=r'95\% radius'),
        Line2D([],[],color=colors[0],lw=1.1,ls='--',label=r'50\% radius')]
axs[0].legend(handles=legend,loc='lower left',fontsize=8,facecolor='white',edgecolor='none',framealpha=.9)
name='landing_dispersion_urrg_satellite'
fig.savefig(ROOT/f'figures/{name}.pgf',bbox_inches='tight')
fig.savefig(ROOT/f'figures/{name}.pdf',bbox_inches='tight')
subprocess.run(['pdftoppm','-scale-to','2000','-png','-singlefile',str(ROOT/f'figures/{name}.pdf'),str(ROOT/f'figures/{name}')],check=True)
plt.close(fig)
out=[]
def macro(name,value):out.append('\\newcommand{\\'+name+'}{'+str(value)+'}')
macro('FullFlightN',s['samples_per_regime']);macro('RailLength',f'{s["rail_length_m"]:g}')
for regime,prefix in [('light','Light'),('moderate','Moderate'),('breezy','Breezy')]:
    g=s['regimes'][regime]
    macro(prefix+'Complete',g['complete']);macro(prefix+'Aborted',g['aborted_or_incomplete'])
    macro(prefix+'Radius',f'{g["pad_radius_m"]["p95"]/1000:.2f}')
    macro(prefix+'Median',f'{g["pad_radius_m"]["p50"]/1000:.2f}')
(ROOT/'docs/slides/fullflight-results.tex').write_text('\n'.join(out)+'\n')
metadata={'service':'USGSImageryOnly / USGS The National Map',
          'attribution':'USDA, USGS The National Map: Orthoimagery. Data refreshed June, 2024.v1.2',
          'imagery_type':'primarily NAIP aerial orthophotography; satellite-view basemap',
          'figure_generated_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
          'imagery_retrieved_utc':request['retrieved_utc'],
          'imagery_sha256':hashlib.sha256((ROOT/'inputs/imagery/urrg-ortho.jpg').read_bytes()).hexdigest(),
          'projection':'WGS84 azimuthal equidistant, centered on URRG launch pad',
          'launch_latitude_deg':42.70416776971639,'launch_longitude_deg':-77.19029501648315,
          'image_extent_m':{k:extent[k] for k in ['xmin','xmax','ymin','ymax']},
          'display_extent_km':float(extent_km),'all_complete_apogees_and_landings_inside_display':bool(largest<extent_km),
          'coordinate_origin':'launch pad, NOT apogee',
          'limits':'flat ground at pad elevation; no terrain interception; radius statistics conditional on complete flights'}
(ROOT/'results/satellite-map-provenance.json').write_text(json.dumps(metadata,indent=2)+'\n')
print('Satellite-view full-flight map generated; all completed landings inside frame.')
