"""Combined-deck scientific figures: real Matplotlib PGF/pdfLaTeX backend."""
from pathlib import Path
from collections import Counter
import argparse,json
import numpy as np
import matplotlib
matplotlib.use('pgf')
matplotlib.rcParams.update({'pgf.texsystem':'pdflatex','text.usetex':True,'font.family':'sans-serif','font.size':10,'pgf.rcfonts':False,'axes.spines.top':False,'axes.spines.right':False})
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'docs/figures';OUT.mkdir(exist_ok=True)
COL={1:'#b5b5b5',2:'#FF7F0E',3:'#8AAEE8',4:'#cbdaf2'}
def save(fig,name):
    fig.savefig(OUT/(name+'.pdf'));fig.savefig(OUT/(name+'.pgf'))
    p=OUT/(name+'.pgf');p.write_text('\n'.join(x.rstrip() for x in p.read_text().splitlines())+'\n');plt.close(fig)
def geometry():
    source=ROOT/'validation/forward_geometry_figure_source.json'
    if not source.exists():
        from prepare_forward_gap_readback import boundary
        from audit_forward_results import sha
        p=ROOT/'runs/forward_5_al_pilot_003/mesh.json';mesh=json.loads(p.read_text());xyz={int(n):np.array(v)*1000 for n,v in mesh['nodes_m'].items()}
        # Display corner facets of the exterior quadratic mesh at slide scale.
        # This figure approximation does not change the solved mesh.
        ix=[(0,1,2)];surfaces={}
        for mat in range(1,5):
            faces=boundary(mesh,mat);surfaces[mat]=[[xyz[f[i]].tolist() for i in tri] for f in faces for tri in ix]
        counts=Counter(tuple(sorted(tuple(round(x,7) for x in p) for p in f)) for faces in surfaces.values() for f in faces)
        for k in surfaces:surfaces[k]=[f for f in surfaces[k] if counts[tuple(sorted(tuple(round(x,7) for x in p) for p in f))]==1]
        source.write_text(json.dumps({'source_mesh_sha256':sha(p),'surface_triangles_mm':surfaces},separators=(',',':'))+'\n')
    surfaces=json.loads(source.read_text())['surface_triangles_mm']
    fig=plt.figure(figsize=(8.8,3.8),layout='constrained');ax=fig.add_subplot(121,projection='3d')
    points=[];colors=[]
    for mat in [1,2,3,4]:
        pts=np.array(surfaces[str(mat)])[:,:,[2,0,1]];points.extend(pts);colors.extend([COL[mat]]*len(pts))
    ax.add_collection3d(Poly3DCollection(points,facecolor=colors,edgecolor='none',linewidth=0,alpha=1))
    ax.set(xlim=(-48,101),ylim=(51,83),zlim=(0,32),xlabel='Axial $z$ (mm)',ylabel='$x$ (mm)',zlabel='',title='Actual forward-ring sector')
    ax.set_box_aspect((150,60,45));ax.view_init(elev=-23,azim=-65);ax.set_yticks([55,80]);ax.set_zticks([]);ax.tick_params(labelsize=8)
    ax=fig.add_subplot(122)
    data=json.loads((ROOT/'validation/ring_cad_audit_20261204.json').read_text())[1]
    shoulder=-1.430485562397129
    for edge in data['section_xy_mm']:
        p=np.array(edge)
        if min(p[:,1])>0:ax.plot(shoulder-p[:,0],p[:,1],color='#5B5B5B',lw=1.4)
    ax.fill_between([.127,100.0125],73.787,81.4832,color='#8AAEE8',alpha=.7,label='Two effective CFRP bands')
    ax.fill_between([0,50.13325],73.66,73.787,color='#FF7F0E',label='5-thou epoxy')
    ax.fill_between([0,.127],73.66,78.486,color='#FF7F0E')
    ax.axhline(71.4375,color='#7A0101',ls='--',lw=1,label='Original tube inner radius')
    ax.set(xlim=(-5,103),ylim=(65,83),xlabel='Axial distance from shoulder (mm)',ylabel='Radius (mm)',title='Larger local winding diameter')
    ax.annotate('Radial hole section',xy=(38.1,73.66),xytext=(53,69),arrowprops={'arrowstyle':'->','color':'#5B5B5B'},fontsize=8)
    ax.legend(loc='lower left',fontsize=8);ax.grid(alpha=.15)
    save(fig,'end_ring_geometry')
def curves():
    no=json.loads((ROOT/'validation/ring_revision_results.json').read_text())['primary_cases']
    fwd=json.loads((ROOT/'validation/forward_ring_results.json').read_text())['cases'];reg=json.loads((ROOT/'validation/forward_ring_registry.json').read_text())
    fwd=[r for r in fwd if r['run'] in reg['primary_cases']];assert len(fwd)==6
    gap=json.loads((ROOT/'validation/forward_unbonded_gap_audit.json').read_text())['cases']
    fig,axs=plt.subplots(2,3,figsize=(9,4.9),layout='constrained',sharex=True,sharey=True)
    for ai,(name,rows,factor) in enumerate([('Nozzle',no,1),('Forward',fwd,16)]):
        for j,(mode,title) in enumerate([('epoxy_aluminium','Epoxy/aluminium'),('cf_epoxy','Carbon/epoxy'),('ply_ply','Mid-wall ply proxy')]):
            ax=axs[ai,j]
            for row in sorted([r for r in rows if r['mode']==mode],key=lambda r:r['bondline_mm']):
                g=row.get('omitted_contact_applicability',gap.get(row['run']))
                assert g is not None
                data=np.genfromtxt(ROOT/'runs'/row.get('readback_run',row['run'])/'joint_history.csv',delimiter=',')[:,:6]
                data=data[data[:,0]<=g['last_valid_load_time']+1e-12]
                x=data[:,0]*row['maximum_pull_mm'];y=-data[:,1]*factor/(np.pi*.0714375**2)/6894.757293
                thin=row['bondline_mm']<.2;color='#08357E' if thin else '#38761D'
                ax.plot(np.r_[0,x],np.r_[0,y],color=color,ls='-' if thin else '--',label='5 thou' if thin else '10 thou')
                initiation=json.loads((ROOT/'validation/cohesive_initiation'/f'{row["run"]}.json').read_text())
                onset_time=initiation['first_initiation_time']
                if onset_time is not None and onset_time<=g['last_valid_load_time']+1e-12:
                    on=int(np.argmin(abs(data[:,0]-onset_time)))
                    assert abs(data[on,0]-onset_time)<1e-10
                    ax.plot(x[on],y[on],'o',color=color,ms=4)
                if g['first_closure_bracket_equivalent_psi']:ax.plot(x[-1],y[-1],'s',mec=color,mfc='white',ms=5)
            ax.axhline(850,ls=':',color='#7A0101',lw=1);ax.grid(alpha=.15);ax.set(xlim=(0,.61))
            if ai==0:ax.set_title(title)
            if ai==1:ax.set_xlabel('Axial pull (mm)')
            if j==0:ax.set_ylabel(name+'\nEquivalent axial pressure (psi)')
    axs[0,0].legend(fontsize=9,loc='upper left');save(fig,'end_ring_curves')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--geometry-only',action='store_true');args=a.parse_args();geometry()
    if not args.geometry_only:curves()
