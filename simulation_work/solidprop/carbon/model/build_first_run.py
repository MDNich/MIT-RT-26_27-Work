"""Prepare explicitly assumed first-run inputs; does not launch ANSYS."""
import json, math, shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'configs/first_run'
v=.66; Em=372*6.894757293e6; Ef=294e9
# Missing transverse fibre stiffness and Poisson ratios are screening assumptions.
E1=v*Ef+(1-v)*Em
E2=1/(v/15e9+(1-v)/Em)
Gm=Em/(2*1.35); G12=1/(v/15e9+(1-v)/Gm)
nu12=v*.2+(1-v)*.35; nu23=.35
rho=v*1800+(1-v)*1100
mat=dict(E1=E1,E2=E2,E3=E2,G12=G12,G31=G12,G23=E2/(2*(1+nu23)),nu12=nu12,nu13=nu12,nu23=nu23,rho=rho)
config={'status':'First-run screening; assumed properties, not a qualified material card',
 'user_assumption':'Identical final cured properties for 80 C / 1 h and 55 C / 2 h. No cure reaction or residual cure stress prediction.',
 'material_SI':mat,'pass_thickness_m':.0038481,'pass_counts':[2,4,6],
 'material_basis':{'E1':'linear fibre/matrix mixture','E2_E3':'inverse mixture; assumed fibre transverse E=15 GPa','G12_G31':'inverse mixture; assumed fibre shear G=15 GPa','matrix':'MAX HTE published cured E; Poisson ratio 0.35 assumed','fibre_Poisson_ratio':.2,'void_fraction_assumed':0,'density':'linear mixture; resin density 1100 kg/m3 assumed applicable after cure'},
 'joint':{'model':'2D plane-stress unit-width stepped lap joint; independent local approximation, not ACP solid export','overlap_mm':50.00625,'bondline_mm':.5,'aluminium_thickness_mm':5,'aluminium_E_GPa':69,'aluminium_nu':.33,'loaded_CF_length_mm':100.0125,'pressure_seal_diameter_mm':142.875,'mechanisms':['ply_ply','cf_epoxy','epoxy_aluminium'],'cohesive_law_assumed':{'normal_strength_MPa':20,'shear_strength_MPa':25,'GI_J_m2':250,'GII_J_m2':750,'alpha':.02,'beta':1},'qualification':'No interface calibration. Identical surrogate law used at each location in separate cases; other interfaces tied.'},
 'thermal':{'model':'axisymmetric radial conduction through actual liner and two-pass CFRP wall','initial_C':25,'hot_wall_C':125,'pulse_s':10,'cooling_until_s':120,'outer_adiabatic':True,'inner_wall_after_pulse_C':25,'phenolic_assumed':{'k_W_mK':.3,'rho_kg_m3':1400,'cp_J_kgK':1200},'CFRP_assumed':{'k_radial_W_mK':.5,'rho_kg_m3':rho,'cp_J_kgK':900},'qualification':'Illustrative 100 K prescribed solid-wall pulse, reported per 100 K; not a firing prediction. No ablation, decomposition or chemistry.'},
 'native_scope':'ACP laminate creation and pressure solve; local cohesive-zone mechanical runs; transient heat transfer; explicitly separated evidence.'}
(ROOT/'configs/first_run_assumptions.json').write_text(json.dumps(config,indent=2)+'\n')
p=OUT/'acp_build_002';p.mkdir(exist_ok=False)
shutil.copy2(ROOT/'runs/mapdl_probe_002/booster_reference.cdb',p/'booster_reference.cdb')
(p/'parameters.json').write_text(json.dumps(config,indent=2)+'\n')
