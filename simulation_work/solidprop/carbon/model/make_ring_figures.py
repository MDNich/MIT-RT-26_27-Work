"""CAD and native-result figures, genuine Matplotlib PGF/pdfLaTeX."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('pgf')
matplotlib.rcParams.update({'pgf.texsystem':'pdflatex','text.usetex':True,'font.family':'sans-serif','font.size':10,'pgf.rcfonts':False,'axes.spines.top':False,'axes.spines.right':False})
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'docs/figures';OUT.mkdir(exist_ok=True)
COL={1:'#b5b5b5',2:'#FF7F0E',3:'#8AAEE8',4:'#cbdaf2'}
def save(fig,name):
    fig.savefig(OUT/(name+'.pdf'));fig.savefig(OUT/(name+'.pgf'))
    p=OUT/(name+'.pgf');p.write_text('\n'.join(x.rstrip() for x in p.read_text().splitlines())+'\n');plt.close(fig)
def main():
    data=json.loads((ROOT/'validation/ring_cad_audit_20261204.json').read_text())
    fig,axs=plt.subplots(2,1,figsize=(7,4.6),layout='constrained')
    for ax,row,title in zip(axs,data,['Nozzle carrier: 5.625 in cylindrical land','Forward ring: 5.800 in main cylinder']):
        for edge in row['section_xy_mm']:
            p=np.array(edge)
            if min(p[:,1])>0:ax.plot(p[:,0],p[:,1],color='#08357E',lw=1.4)
        ax.axhline(71.4375,color='#7A0101',ls='--',lw=1,label='Specified case inner radius')
        ax.set(xlabel='Native axial coordinate (mm)',ylabel='Radius (mm)',title=title);ax.grid(alpha=.2)
    axs[1].legend(fontsize=8,loc='lower left');save(fig,'ring_native_cad')
    meta=json.loads((ROOT/'configs/ring_revision_20261204/nozzle_5_cf_pilot_001/case_metadata.json').read_text())
    fig,axs=plt.subplots(1,2,figsize=(7,4.0),layout='constrained',width_ratios=[1.2,1])
    for ax in axs:
        for key,poly in meta['polygon_r_z_mm'].items():
            p=np.array(poly);ax.add_patch(Polygon(p[:,[1,0]],fc=COL[int(key)],ec='#5B5B5B',lw=.5))
        ax.set(xlabel='Axial distance inward from shoulder (mm)',ylabel='Radius (mm)');ax.grid(alpha=.15)
    axs[0].set(xlim=(-88,103),ylim=(42,83),title='Native metal and two-pass local joint')
    axs[1].set(xlim=(-2,54),ylim=(66,81),title='Bonded lip and epoxy-filled groove')
    axs[0].text(-50,60,'Aluminium',ha='center',fontsize=9)
    axs[1].text(19,77,'CFRP',ha='center',fontsize=9)
    axs[1].annotate('Epoxy',xy=(44,69),xytext=(15,67),arrowprops={'arrowstyle':'->','color':'#FF7F0E'},color='#FF7F0E')
    save(fig,'ring_nozzle_model')
if __name__=='__main__':main()
