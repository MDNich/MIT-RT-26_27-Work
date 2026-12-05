"""Verify native uniform-patch initiation and completed engineering read-backs."""
from pathlib import Path
import json,hashlib,sys,subprocess
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
p=ROOT/'runs/cohesive_output_verify_001';term=json.loads((p/'terminal.json').read_text(encoding='utf-8-sig'));assert term['exit_code']==0
for a in term['inputs']:assert hashlib.sha256((p/a['name']).read_bytes()).hexdigest().upper()==a['sha256']
assert '*** ERROR ***' not in (p/'case.out').read_text()
m=json.loads((p/'case_metadata.json').read_text())
reader_py=ROOT.parents[1]/'avionics/powerboardsim/2/.runtime/venv/bin/python'
subprocess.run([str(reader_py),str(ROOT/'model/decode_cohesive_verification.py')],check=True,cwd=ROOT)
decoded=json.loads((ROOT/'validation/cohesive_uniform_patch_decoded.json').read_text())
raw=np.array(decoded['rows']);assert raw.shape==(300,7) and np.isfinite(raw).all()
checks=[]
for patch in m['patches']:
 a=raw[raw[:,1]==patch['element']];t=a[:,0];dn=a[:,2];dt=a[:,3];sn=a[:,4];st=a[:,5]
 expected_dn=t*patch['normal_onset_multiple_final']*.5e-6
 expected_dt=t*patch['shear_onset_multiple_final']*1.2e-6
 assert np.max(abs(dn-expected_dn))<1e-12,(patch,dn,expected_dn)
 assert np.max(abs(abs(dt)-abs(expected_dt)))<1e-12
 idx=np.sqrt((np.maximum(dn,0)/.5e-6)**2+(dt/1.2e-6)**2)
 dm=np.clip((1-1/np.maximum(idx,1e-30))/.98,0,1)
 en=4e13*dn*np.where(dn>0,1-dm,1);et=25e6/1.2e-6*dt*(1-dm)
 err=float(max(np.max(abs(en-sn))/20e6,np.max(abs(et-st))/25e6));assert err<1e-5,(patch,err)
 hit=np.flatnonzero(dm>1e-4);eng=np.flatnonzero(a[:,6]>1e-8)
 checks.append({'element':patch['element'],'type':patch['type'],'mode':patch['mode'],'max_relative_traction_error':err,'first_softening_time':float(t[hit[0]]) if len(hit) else None,'first_positive_SEND_DAMAGE_time':float(t[eng[0]]) if len(eng) else None,'SEND_at_final':float(a[-1,6])})
record={'native_uniform_patches_passed':True,'native_errors':0,'patches':checks,'law_interpretation':'Initiation uses native stiffness reduction confirmed against normalized tensile-opening/shear jump; compression retains normal stiffness. SEND,DAMAGE is an energy output and is not used as the initiation flag.','references':['https://ansyshelp.ansys.com/public/Views/Secured/corp/v261/en/ans_thry/thy_mat11.html','https://ansyshelp.ansys.com/public/Views/Secured/corp/v261/en/pdf/Ansys_Mechanical_APDL_Fracture_Analysis_Guide.pdf#page=158','https://ansyshelp.ansys.com/public/Views/Secured/corp/v261/en/ans_elem/Hlp_E_INTER204.html'],'publication_approved':False}
record['uniform_patch_readback']={'record':'validation/cohesive_uniform_patch_decoded.json','source_RST_sha256':decoded['source_RST_sha256'],'method':'Full native tangential vector, checked against prescribed nodal motion and preserved original ETABLE columns'}
if '--finalize' in sys.argv:
 no=json.loads((ROOT/'validation/ring_revision_results.json').read_text());fw=json.loads((ROOT/'validation/forward_ring_registry.json').read_text());tags=[r['run'] for r in no['primary_cases']+no['controls'] if 'pilot' not in r['run']]+fw['primary_cases']+fw['selected_controls']
 reader_py=ROOT.parents[1]/'avionics/powerboardsim/2/.runtime/venv/bin/python'
 subprocess.run([str(reader_py),str(ROOT/'model/verify_cohesive_point_layout.py'),*tags],check=True,cwd=ROOT)
 rows={tag:json.loads((ROOT/'validation/cohesive_initiation'/f'{tag}.json').read_text()) for tag in tags}
 for tag,row in rows.items():
  assert row['separation_criterion_and_native_traction_onset_agree'] and row['native_ETABLE_max_traction_difference_Pa']<1e-4
  assert row['maximum_full_path_damage_law_difference']<1e-4,tag
 subprocess.run([sys.executable,str(ROOT/'model/audit_forward_results.py')],check=True,cwd=ROOT)
 record.update(publication_approved=True,verified_cases=tags,maximum_full_path_law_difference=max(r['maximum_full_path_damage_law_difference'] for r in rows.values()))
(ROOT/'validation/cohesive_initiation_verification.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps(record,indent=2))
