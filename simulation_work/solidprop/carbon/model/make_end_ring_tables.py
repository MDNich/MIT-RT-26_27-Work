"""Rounded presentation summaries, limited to positive-clearance histories."""
from pathlib import Path
import json,math
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
# SEND,DAMAGE is an energy output, not the damage initiation parameter.
# Publication must wait for a verified traction/separation interpretation.
onset_verification=ROOT/'validation/cohesive_initiation_verification.json'
assert onset_verification.is_file(), 'Publication held: verify cohesive initiation independently of SEND,DAMAGE'
assert json.loads(onset_verification.read_text()).get('publication_approved') is True
def read(name):return json.loads((ROOT/'validation'/name).read_text())
def psi(v):return str(int(round(v/10)*10))
no=read('ring_revision_results.json');fwd=read('forward_ring_results.json');reg=read('forward_ring_registry.json');gaps=read('forward_unbonded_gap_audit.json')['cases']
by={r['run']:r for r in fwd['cases']};assert all(tag in by for tag in reg['primary_cases']) and len(reg['primary_cases'])==6
fr=[by[tag] for tag in reg['primary_cases']];fc=[by[tag] for tag in reg['selected_controls']]
assert not fc and set(reg['skipped_controls'])=={'forward_5_al_mesh_001','forward_5_al_time_001'}
allrows=[]
for name,rows,factor in [('Nozzle',no['primary_cases']+no['controls'],1),('Forward',fr+fc,16)]:
    for r in rows:
        if 'pilot' in r['run']:continue
        gap=r.get('omitted_contact_applicability',gaps.get(r['run']));assert gap
        a=np.genfromtxt(ROOT/'runs'/r.get('readback_run',r['run'])/'joint_history.csv',delimiter=',')[:,:6]
        a=a[a[:,0]<=gap['last_valid_load_time']+1e-12];p=-a[:,1]*factor/(np.pi*.0714375**2)/6894.757293
        initiation=read('cohesive_initiation/'+r['run']+'.json')
        onset_time=initiation['first_initiation_time']
        within=onset_time is not None and onset_time<=gap['last_valid_load_time']+1e-12
        rr={'ring':name,'run':r['run'],'mode':r['mode'],'bondline_mm':r['bondline_mm'],'valid_prefix_peak_psi':float(max(p)),
            'first_damage_within_applicable_prefix_psi':initiation['first_initiation_equivalent_psi'] if within else None,
            'initiation_bracket_psi':initiation['initiation_bracket_psi'] if within else None,
            'closure_bracket_psi':gap['first_closure_bracket_equivalent_psi'],'gap_at_first_850_state_mm':gap['minimum_gap_at_first_850_state_mm'],
            'source_first_damage_psi':initiation['first_initiation_equivalent_psi'],
            'legacy_energy_event_psi':initiation['legacy_first_positive_SEND_DAMAGE_psi'],
            'positive_clearance_at_850':gap['minimum_gap_at_first_850_state_mm'] is not None and gap['minimum_gap_at_first_850_state_mm']>0}
        allrows.append(rr)
primary_ids={r['run'] for r in no['primary_cases']+fr};primary=[r for r in allrows if r['run'] in primary_ids]
controls=[r for r in allrows if r['run'] not in primary_ids]
def row(ring,mode,t):return next(r for r in primary if r['ring']==ring and r['mode']==mode and abs(r['bondline_mm']-t*.0254)<1e-9)
def cell(r):
    v=r['first_damage_within_applicable_prefix_psi']
    if v is None:return 'None to '+str(math.floor(r['valid_prefix_peak_psi']/10)*10)
    vals=[v]+[x['first_damage_within_applicable_prefix_psi'] for x in controls if x['ring']==r['ring'] and x['mode']==r['mode'] and x['bondline_mm']==r['bondline_mm'] and x['first_damage_within_applicable_prefix_psi'] is not None]
    return psi(min(vals))+'--'+psi(max(vals)) if len(vals)>1 else psi(v)
table=r'\centering\begin{tabular}{llrr}\toprule Ring & Interface & 5 thou & 10 thou\\\midrule'+'\n'
for name in ['Nozzle','Forward']:
    for mode,label in [('epoxy_aluminium','Epoxy/Al'),('cf_epoxy','Carbon/epoxy'),('ply_ply','Mid-wall ply proxy')]:
        table+=f'{name} & {label} & {cell(row(name,mode,5))} & {cell(row(name,mode,10))}'+r'\\'+'\n'
    if name=='Nozzle':table+=r'\midrule'+'\n'
table+=r'\bottomrule\end{tabular}\par\smallskip\raggedright\scriptsize Equivalent axial psi. Nozzle ranges include completed controls; forward values are unrefined main cases. \emph{None to} means no onset before the contact or imposed-pull limit, not an ultimate capacity.'+'\n'
(ROOT/'docs/end-ring-table.tex').write_text(table)
summary=r'\begin{itemize}'+'\n'
summary+=r'\item \textbf{Nozzle joint:} assumed epoxy/aluminium damage starts around '+cell(row('Nozzle','epoxy_aluminium',5))+r' psi with 5 thou and '+cell(row('Nozzle','epoxy_aluminium',10))+r' psi with 10 thou (equivalent axial load).'+'\n'
for t in [5,10]:
    rr=[row('Forward',mode,t) for mode in ['epoxy_aluminium','cf_epoxy','ply_ply']]
    seen=[r for r in rr if r['first_damage_within_applicable_prefix_psi'] is not None]
    if seen:
        r=min(seen,key=lambda r:r['first_damage_within_applicable_prefix_psi']);name={'epoxy_aluminium':'epoxy/aluminium','cf_epoxy':'carbon/epoxy','ply_ply':'mid-wall ply proxy'}[r['mode']]
        summary+=f'\\item \\textbf{{Forward, {t} thou:}} first damage is at the {name} interface, about {cell(r)} psi equivalent axial load.\n'
    else:
        p=min(r['valid_prefix_peak_psi'] for r in rr)
        summary+=f'\\item \\textbf{{Forward, {t} thou:}} no interface damage through about {psi(p)} psi in the common applicable range; omitted contact or the imposed-pull limit bounds the result.\n'
summary+=r'\end{itemize}'+'\n';(ROOT/'docs/end-ring-summary.tex').write_text(summary)
gaptext=[]
for ring in ['Nozzle','Forward']:
    parts=[]
    for t in [5,10]:
        rr=[row(ring,mode,t) for mode in ['epoxy_aluminium','cf_epoxy','ply_ply']]
        closed=[v for r in rr if r['closure_bracket_psi'] for v in r['closure_bracket_psi']]
        if closed:parts.append(f'{t} thou closes at roughly {psi(min(closed))}--{psi(max(closed))} psi')
        else:parts.append(f'{t} thou stays open through the imposed pull')
    gaptext.append('\\textbf{'+ring+' tip clearance:} '+'; '.join(parts)+'.')
(ROOT/'docs/end-ring-gap-summary.tex').write_text('\\footnotesize\n'+'\\par\\smallskip\n'.join(gaptext)+'\n')
def closure_pressure(g):
    a=np.array(g['gap_history']);ids=np.flatnonzero(a[:,2]<=0)
    if not len(ids):return None
    k=int(ids[0]);assert k>0
    q=a[k-1:k+1];return float(q[0,1]+(q[1,1]-q[0,1])*q[0,2]/(q[0,2]-q[1,2]))
convergence=[]
checks=r'\footnotesize\begin{itemize}'+'\n'
checks+=r'\item Native CAD volume and quadratic mesh checks agree. Reactions close to below 0.01\%.'+'\n'
checks+=r'\item Cohesive patches verify traction/separation onset. Native field read-back and independent nodal jumps agree.'+'\n'
checks+=r'\item Forward mesh/increment refinements were skipped by request; their convergence is not quantified.'+'\n'
for name,ctrls,prim in [('Nozzle',no['controls'],no['primary_cases']),('Forward',fc,fr)]:
    for c in ctrls:
        if 'mesh' not in c['run'] and 'time' not in c['run']:continue
        base=next(r for r in prim if r['mode']==c['mode'] and r['bondline_mm']==c['bondline_mm'])
        a=read('cohesive_initiation/'+base['run']+'.json')['first_initiation_equivalent_psi'];b=read('cohesive_initiation/'+c['run']+'.json')['first_initiation_equivalent_psi'];kind='mesh' if 'mesh' in c['run'] else 'increment'
        if name=='Forward':
            p0=closure_pressure(gaps[base['run']]);p1=closure_pressure(gaps[c['run']]);assert p0 is not None and p1 is not None
            change=abs(p1/p0-1)*100;percent=(r'$<1$' if change<1 else f'{change:.0f}')
            onset_change=abs(b/a-1)*100;onset_percent=(r'$<1$' if onset_change<1 else f'{onset_change:.0f}')
            checks+=f'\\item Forward {kind} control: onset changes {onset_percent}\\%; tip closure {percent}\\%.\n'
            convergence.append({'control':c['run'],'quantity':'Interpolated tip-contact onset in local pull model','base_psi':p0,'control_psi':p1,'relative_change':abs(p1/p0-1),'initial_stiffness_relative_change':abs(c['full_ring_initial_stiffness_kN_per_mm']/base['full_ring_initial_stiffness_kN_per_mm']-1)})
        elif a is not None and b is not None:
            change=abs(b/a-1)*100;percent=(r'$<1$' if change<1 else f'{change:.0f}')
            checks+=f'\\item {name} {kind} control: damage onset changes {percent}\\%.\n'
        else:checks+=f'\\item {name} {kind} control: no onset comparison where the applied path has no damage.\n'
checks+=r'\item Forward solids pass strict shape checks. Documented triangular cohesive degenerations need an explicit checker exception; thin-bond shape warnings remain.'+'\n'+r'\end{itemize}'+'\n'
(ROOT/'docs/end-ring-checks.tex').write_text(checks)
(ROOT/'validation/end_ring_summary.json').write_text(json.dumps({'scope':'Local axial screening; values limited by omitted tip contact','primary_cases':primary,'controls':controls,'forward_convergence':convergence,'qualified_burst_pressure':None,'qualified_minimum_pass_count':None},indent=2)+'\n')
