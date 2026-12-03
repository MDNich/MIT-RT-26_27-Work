"""PGF/pdfLaTeX figures for the input audit, not simulation result plots."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('pgf')
matplotlib.rcParams.update({'pgf.texsystem':'pdflatex','text.usetex':True,
    'font.family':'serif','font.size':10,'pgf.rcfonts':False})
import matplotlib.pyplot as plt
from matplotlib.patches import Circle

ROOT=Path(__file__).resolve().parents[1]
data=json.loads((ROOT/'configs/material_source_audit.json').read_text())
g=json.loads((ROOT/'validation/geometry_audit.json').read_text())[0]
out=ROOT/'docs/figures'
out.mkdir(exist_ok=True)
fig,ax=plt.subplots(1,2,figsize=(7.0,3.15),layout='constrained')
ro=g['outer_diameter_mm']/2
ri=g['inner_diameter_mm']/2
ax[0].add_patch(Circle((0,0),ro,facecolor='#9ecae1',edgecolor='#08519c'))
ax[0].add_patch(Circle((0,0),ri,facecolor='white',edgecolor='#08519c'))
ax[0].set(xlim=(-85,85),ylim=(-85,85),aspect='equal',xlabel=r'$x$ (mm)',ylabel=r'$z$ (mm)',title='Booster liner cross-section')
ax[0].text(0,8,r'ID $130.175$ mm',ha='center')
ax[0].text(0,-12,r'OD $142.875$ mm',ha='center')
v=data['matrix']['reported_tensile_shear']
ax[1].plot([x['temperature_C'] for x in v],[x['strength_psi']*0.006894757293 for x in v],'o-',color='#b35806')
ax[1].set(xlabel=r'Temperature (${}^\circ$C)',ylabel='Reported shear strength (MPa)',ylim=(0,32),
          title='MAX HTE datasheet test values')
ax[1].grid(alpha=.2)
fig.savefig(out/'input_audit.pdf')
fig.savefig(out/'input_audit.pgf')
# Matplotlib includes a whitespace-only preamble comment; normalize generated
# text without changing any drawing commands or the vector PDF.
pgf=out/'input_audit.pgf'
pgf.write_text('\n'.join(line.rstrip() for line in pgf.read_text().splitlines())+'\n')
plt.close(fig)
