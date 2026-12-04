"""Scientific vector plots using genuine Matplotlib PGF/pdfLaTeX."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('pgf')
matplotlib.rcParams.update({'pgf.texsystem':'pdflatex','text.usetex':True,'font.family':'sans-serif','font.size':10,'pgf.rcfonts':False,'axes.spines.top':False,'axes.spines.right':False})
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Circle
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'docs/figures';OUT.mkdir(exist_ok=True)
COL=['#08357E','#38761D','#FF7F0E'];RED='#7A0101'
r=json.loads((ROOT/'validation/first_run_results.json').read_text())
def save(fig,name):
 fig.savefig(OUT/(name+'.pdf'));fig.savefig(OUT/(name+'.pgf'))
 p=OUT/(name+'.pgf');p.write_text('\n'.join(x.rstrip() for x in p.read_text().splitlines())+'\n');plt.close(fig)
def read(tag,file,n):return np.genfromtxt(ROOT/'runs'/tag/file,delimiter=',')[:,:n]
fig,ax=plt.subplots(2,1,figsize=(5.8,4.2),layout='constrained',height_ratios=[1,1])
ax[0].add_patch(Circle((0,0),79.134,fc='#8AAEE8',ec=COL[0]));ax[0].add_patch(Circle((0,0),71.438,fc='#d2bd9d',ec='#5B5B5B'));ax[0].add_patch(Circle((0,0),65.088,fc='white',ec='#5B5B5B'))
ax[0].set(xlim=(-90,145),ylim=(-90,90),aspect='equal');ax[0].axis('off');ax[0].text(85,45,'CFRP',color=COL[0]);ax[0].text(85,15,'Phenolic liner');ax[0].text(0,0,'Bore',ha='center');ax[0].set_title('Actual liner dimensions; two assumed winding passes',fontsize=10)
ax[1].add_patch(Rectangle((0,-5.5),50,5,fc='#b5b5b5',ec='#5B5B5B'))
ax[1].add_patch(Rectangle((0,-.5),50,.5,fc=COL[2],ec=COL[2]))
ax[1].add_patch(Rectangle((0,0),100,3.848,fc='#8AAEE8',ec=COL[0]));ax[1].add_patch(Rectangle((0,3.848),100,3.848,fc='#cbdaf2',ec=COL[0]))
ax[1].text(22,-3,'Aluminium',ha='center',fontsize=9);ax[1].text(70,2,'CFRP',ha='center');ax[1].set(xlim=(-2,103),ylim=(-7,11),xlabel='Axial distance (mm)',ylabel='Radial offset (mm)',title='Idealized joint section (radial scale enlarged)');save(fig,'first_run_geometry')
fig,ax=plt.subplots(2,1,figsize=(6.0,4.3),layout='constrained')
x=np.arange(3)
ax[0].bar(x,[v['mid_reference_radial_displacement_mm'] for v in r['pressure']],color=COL,width=.5)
ax[0].set(xticks=x,xticklabels=['2 passes','4 passes','6 passes'],ylabel='Radial displacement (mm)');ax[0].grid(axis='y',alpha=.2)
ax[1].bar(x,[v['mid_fibre_stress_max_MPa'] for v in r['pressure']],color=COL,width=.5)
ax[1].set(xticks=x,xticklabels=['2 passes','4 passes','6 passes'],ylabel='Fibre-direction stress (MPa)');ax[1].grid(axis='y',alpha=.2);save(fig,'first_run_pressure')
fig,ax=plt.subplots(figsize=(6.0,4.2),layout='constrained')
for row,col,label in zip(r['joints'],COL,['Carbon/epoxy','Ply/ply','Epoxy/aluminium']):
 a=read(row['run'],'joint_history.csv',6);px=2*a[:,1]/.0714375/6894.757293
 ax.plot(a[:,0]*.5,px,color=col,label=label)
 ids=np.flatnonzero(a[:,3]>1e-8)
 if len(ids):ax.plot(a[ids[0],0]*.5,px[ids[0]],'o',color=col,ms=5)
ax.axhline(850,ls='--',color=RED,lw=1,label='850 psi reference');ax.set(xlabel='Applied axial displacement (mm)',ylabel='Equivalent axial pressure (psi)',ylim=(0,None));ax.grid(alpha=.2);ax.legend(fontsize=9);save(fig,'first_run_joint')
fig,ax=plt.subplots(figsize=(6.0,4.2),layout='constrained')
a=read('thermal_time_001','thermal_history.csv',5);b=np.genfromtxt(ROOT/'validation/independent_thermal.csv',delimiter=',',skip_header=1)
ax.plot(a[:,0],a[:,1]-25,color=COL[0],label='Liner/CFRP interface (ANSYS)');ax.plot(a[:,0],a[:,2]-25,color=COL[1],label='Outer CFRP surface (ANSYS)');ax.plot(b[:,0],b[:,1]-25,'--',color=COL[2],label='Interface: independent check')
ax.axvspan(0,10,color='#8AAEE8',alpha=.25);ax.set(xlabel='Time (s)',ylabel='Temperature rise per 100 K wall pulse (K)',xlim=(0,120));ax.grid(alpha=.2);ax.legend(fontsize=8);save(fig,'first_run_thermal')
