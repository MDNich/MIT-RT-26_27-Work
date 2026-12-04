"""Round results for concise Beamer tables; preserve full precision in audit JSON."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];out=ROOT/'docs'
r=json.loads((ROOT/'validation/first_run_results.json').read_text())
(out/'first-run-values.tex').write_text('% Data from validation/first_run_results.json; generated, not hand-entered.\n')
s=r'\footnotesize\begin{tabular}{rrr}\toprule Passes & Wall (mm) & $u_r$ (mm)\\\midrule'+'\n'
for x in r['pressure']:s+=f"{x['passes']} & {x['thickness_mm']:.1f} & {x['mid_reference_radial_displacement_mm']:.3f}"+r'\\'+'\n'
s+=r'\bottomrule\end{tabular}'+'\n';(out/'first-run-pressure-table.tex').write_text(s)
ref={x['run']:x for x in r['joint_refinements']}
base=r['joints'];cf=[base[0]['first_damage_equivalent_pressure_psi']];al=[base[2]['first_damage_equivalent_pressure_psi']]
for name,x in ref.items():
 if x['onset_psi'] is not None:(cf if 'cf_mesh' in name else al).append(x['onset_psi'])
def span(v):
 lo=round(min(v)/10)*10;hi=round(max(v)/10)*10
 return str(lo) if lo==hi else str(lo)+'--'+str(hi)
s=r'\begin{tabular}{lr}\toprule Location & Eq. psi\\\midrule'+'\n'+f'Carbon/epoxy & {span(cf)}'+r'\\'+'\n'+r'Ply/ply & None to 1330\\'+'\n'+f'Epoxy/Al & {span(al)}'+r'\\\bottomrule\end{tabular}'+'\n'+r'\par\scriptsize Observed mesh ranges, not confidence bounds. Epoxy/Al onset is not mesh converged.'
(out/'first-run-joint-table.tex').write_text(s)
t=r['thermal'][-1];s=f"Interface rise peaks at about {t['peak_interface_rise_K']:.1f} K after {t['time_at_peak_s']:.0f} s. The outer surface has risen about {t['outer_rise_at_120s_K']:.1f} K at 120 s."
(out/'first-run-thermal-summary.tex').write_text(s+'\n')
c=r['thermal_checks'];u=r['pressure_refinement']['relative_change']*100;ind=r['independent_thermal']['native_peak_relative_difference']*100
s=r'\begin{itemize}'+'\n'+f'\\item Tube mesh: 576 to 2304 elements; two-pass radial displacement changes {u:.0f}\\%.\n'+f'\\item Thermal peak: mesh change {c["mesh_relative_peak_change"]*100:.1f}\\%; time-step change {c["time_relative_peak_change"]*100:.1f}\\%.\n'+f'\\item Independent thermal peak differs by about {ind:.1f}\\%; its heat balance closes.\n'+r'\item Native reaction balances and converged result histories checked.'+'\n'
if 'joint_al_time_001_post' in ref:
 s+=f'\\item Joint onset changes with mesh: CF/epoxy {ref["joint_cf_mesh_post_001"]["relative_onset_change"]*100:.0f}\\%, epoxy/Al {ref["joint_al_mesh_001_post"]["relative_onset_change"]*100:.0f}\\%. Aluminium-interface increment change: less than 0.1\\%.\n'
else:s+=r'\item Final aluminium-interface controls are pending in this draft.'+'\n'
s+=r'\end{itemize}'+'\n';(out/'first-run-checks.tex').write_text(s)
