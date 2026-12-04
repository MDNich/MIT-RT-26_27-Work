"""Concise rounded presentation values; raw native precision stays in audit JSON."""
from pathlib import Path
import json
import math
ROOT=Path(__file__).resolve().parents[1]
r=json.loads((ROOT/'validation/ring_revision_results.json').read_text());rows=r['primary_cases']
assert all('first_damage_equivalent_psi' in x for x in rows),'Primary comparison incomplete'
def psi(x):return str(int(round(x/10)*10))
table=r'\small\begin{tabular}{lrr}\toprule Interface & 5 thou & 10 thou\\\midrule'+'\n'
for mode,label in [('cf_epoxy','Carbon/epoxy'),('epoxy_aluminium','Epoxy/Al'),('ply_ply','Ply/ply')]:
    line=[label]
    for t in [5,10]:
        x=next(x for x in rows if x['run']==f'nozzle_{t}_{dict(cf_epoxy="cf",epoxy_aluminium="al",ply_ply="ply")[mode]}_001')
        value=x['first_damage_equivalent_psi']
        bounds=[value]+[c['first_damage_equivalent_psi'] for c in r['controls'] if c.get('mode')==mode and c.get('bondline_mm')==x['bondline_mm'] and 'pilot' not in c['run'] and c.get('first_damage_equivalent_psi') is not None]
        if value is None:line.append(r'$>'+str(math.floor(x.get('valid_prefix_peak_equivalent_psi',x['peak_equivalent_psi'])/10)*10)+'$')
        elif len(bounds)>1:line.append(psi(min(bounds))+'--'+psi(max(bounds)))
        else:line.append(psi(value))
    table+=' & '.join(line)+r'\\'+'\n'
table+=r'\bottomrule\end{tabular}\par\scriptsize Range: observed 5-thou aluminium-interface controls. Other cells are main meshes. Lower bounds stop at the model applicability limit; they are not ultimate capacity.'+'\n'
(ROOT/'docs/ring-revision-table.tex').write_text(table)
govern=[]
for t in [5,10]:
    x=min([x for x in rows if x['run'].startswith(f'nozzle_{t}_') and x['first_damage_equivalent_psi'] is not None],key=lambda x:x['first_damage_equivalent_psi'])
    govern.append(x)
name={'cf_epoxy':'carbon/epoxy','epoxy_aluminium':'epoxy/aluminium','ply_ply':'ply/ply'}
summary=(f'On the main meshes, first modeled damage occurs at about \\textbf{{{psi(govern[0]["first_damage_equivalent_psi"])}/{psi(govern[1]["first_damage_equivalent_psi"])}}} psi equivalent axial load for \\textbf{{5/10 thou}}.\n\n')
if govern[0]['mode']==govern[1]['mode']:summary+=f'The {name[govern[0]["mode"]]} interface governs both main comparisons.\n'
summary+='\\par\\medskip\nThe bondline choice remains conditional on mesh sensitivity, the actual fit and measured interface properties.\n'
(ROOT/'docs/ring-revision-summary.tex').write_text(summary)
controls=[x for x in r['controls'] if ('mesh' in x['run'] or 'time' in x['run']) and 'first_damage_equivalent_psi' in x]
checks=r'\footnotesize\begin{itemize}'+'\n'+r'\item Native CAD and revolved mesh volumes agree; interface topology and force paths checked.'+'\n'
checks+=r'\item Pilot mesh formulation changes stiffness by about 0.1\%; integrated interface tractions close the small-load balance.'+'\n'
maximb=max(x['max_relative_axial_force_imbalance'] for x in rows+controls)
checks+=f'\\item Main/control axial reaction imbalance: below {max(.01,maximb*100):.2g}\\%.\n'
for c in controls:
    source=c.get('control_source_case')
    if not source:
        source=c['run'].replace('_mesh_001','_001').replace('_time_001','_001')
    base=next(x for x in rows if x['run']==source)
    a=base['first_damage_equivalent_psi'];b=c['first_damage_equivalent_psi']
    if a is not None and b is not None:
        change=abs(b/a-1)*100;kind='Mesh' if 'mesh' in c['run'] else 'Increment'
        checks+=f'\\item {kind} control: first damage changes by about {change:.0f}\\%.\n'
if not controls:checks+=r'\item Selected mesh/increment controls pending; main-case ranking remains provisional.'+'\n'
if any('shape warning' in x['source_warnings'] for x in rows):checks+=r'\item Two mildly skewed quads in the 10-thou mesh are retained and disclosed.'+'\n'
checks+=r'\end{itemize}'+'\n';(ROOT/'docs/ring-revision-checks.tex').write_text(checks)
