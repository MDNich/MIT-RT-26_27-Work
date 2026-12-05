"""Read both native tangents of the closed uniform cohesive verification.

The preserved INTER204 CSV selects only SD/SS,XY. Global UX acts along its
second local tangent; decode the full RST vector without repeating the solve.
"""
from pathlib import Path
import hashlib,json
import numpy as np
from ansys.mapdl import reader
ROOT=Path(__file__).resolve().parents[1]
p=ROOT/'runs/cohesive_output_verify_001'
def sha(f):
    with f.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
terminal=json.loads((p/'terminal.json').read_text(encoding='utf-8-sig'))
assert terminal['exit_code']==0
for item in terminal['inputs']:assert sha(p/item['name']).upper()==item['sha256']
rst_sha=sha(p/'case.rst')
m=json.loads((p/'case_metadata.json').read_text())
old=np.genfromtxt(p/'cohesive_verification.csv',delimiter=',')[:,:7]
r=reader.read_binary(p/'case.rst')
assert r.nsets==30 and old.shape==(300,7)
rows=[];max_jump_error=0.;max_csv_error=0.;max_imposed_error=0.
for k,t in enumerate(r.time_values):
    en,sd,_=r.element_solution_data(k,datatype='EEL')
    ens,ss,_=r.element_solution_data(k,datatype='ENS')
    assert np.array_equal(en,ens)
    nn,u=r.nodal_solution(k,in_nodal_coord_sys=False)
    for patch in m['patches']:
        eid=patch['element'];ix=np.flatnonzero(en==eid);assert len(ix)==1
        nc=3 if patch['type']==204 else 2
        d=sd[ix[0]].reshape(-1,nc).astype(float)
        s=ss[ix[0]].reshape(-1,nc).astype(float)
        assert np.max(np.ptp(d,axis=0))<1e-12
        assert np.max(np.ptp(s,axis=0))<1e-4
        dn=float(d[0,0]);dt=float(np.linalg.norm(d[0,1:]))
        sn=float(s[0,0]);st=float(np.linalg.norm(s[0,1:]))
        expected_n=t*patch['normal_onset_multiple_final']*.5e-6
        expected_t=t*patch['shear_onset_multiple_final']*1.2e-6
        max_jump_error=max(max_jump_error,abs(dn-expected_n),abs(dt-expected_t))
        normal_axis=2 if patch['normal_DOF']=='UZ' else 1
        for node in patch['top_nodes']:
            j=np.flatnonzero(nn==node);assert len(j)==1
            v=u[j[0],:3];expected=np.zeros(3)
            expected[normal_axis]=expected_n;expected[0]=expected_t
            max_imposed_error=max(max_imposed_error,float(np.max(abs(v-expected))))
        a=old[(abs(old[:,0]-t)<1e-12)&(old[:,1]==eid)]
        assert len(a)==1
        # Original ETABLE CSV independently matches the normal and first
        # tangent. The second tangent remains available in native RST records.
        err=max(abs(a[0,2]-dn),abs(a[0,3]-d[0,1]),
                abs(a[0,4]-sn),abs(a[0,5]-s[0,1]))
        max_csv_error=max(max_csv_error,float(err))
        rows.append([float(t),eid,dn,dt,sn,st,float(a[0,6])])
assert max_jump_error<1e-12 and max_imposed_error<1e-12 and max_csv_error<1e-4
assert sha(p/'case.rst')==rst_sha
record={'run':'cohesive_output_verify_001','source_RST_sha256':rst_sha,
        'source_CSV_sha256':sha(p/'cohesive_verification.csv'),
        'reason':'Original CSV reads only the first tangent; INTER204 global UX activates the second. Full-vector readback restores it without a new solve.',
        'maximum_prescribed_jump_difference_m':max_jump_error,
        'maximum_native_imposed_displacement_difference_m':max_imposed_error,
        'maximum_original_native_CSV_difference':max_csv_error,
        'columns':['time','element','normal_jump_m','tangential_jump_m','normal_traction_Pa','tangential_traction_Pa','SEND_DAMAGE'],
        'rows':rows}
(ROOT/'validation/cohesive_uniform_patch_decoded.json').write_text(json.dumps(record,indent=2)+'\n')
print({k:v for k,v in record.items() if k!='rows'})
