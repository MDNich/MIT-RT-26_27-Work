"""Audit retained native records. Does not launch ANSYS or change model inputs."""
import hashlib
import json
import math
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    native=ROOT/'runs/mapdl_probe_002'
    acp=ROOT/'runs/acp_probe_004'
    nt=json.loads((native/'terminal.json').read_text())
    at=json.loads((acp/'terminal.json').read_text())
    assert nt['exit_code']==0 and at['exit_code']==0
    assert digest(native/'model.inp').upper()==nt['source_sha256']
    assert digest(acp/'probe.py').upper()==at['source_sha256']
    log=(native/'probe.out').read_text(errors='replace')
    assert 'NUMBER OF ERROR   MESSAGES ENCOUNTERED=          0' in log
    assert 'LOAD STEP=     1  SUBSTEP=     1' in log
    v=np.fromstring((native/'thermal_check.csv').read_text().strip().rstrip(','),sep=',')
    counts=np.fromstring((native/'mesh_check.csv').read_text().strip().rstrip(','),sep=',')
    assert list(counts)==[612,576]
    ri=.0650875;ro=.0714375;length=.001
    exact_t=100-80*math.log((ri+ro)/2/ri)/math.log(ro/ri)
    exact_q=2*math.pi*length*80/math.log(ro/ri)
    terr=abs(v[0]-exact_t)
    qerr=abs(v[1]/exact_q-1)
    balance=abs(v[1]+v[2])/abs(v[1])
    assert terr<1e-3 and qerr<1e-4 and balance<1e-8
    d=json.loads((acp/'acp_runtime_receipt.json').read_text())
    assert d['passed'] and not d['has_design_layup']
    assert 'mks' in d['unit_system'].lower()
    normals=np.array(d['normals']);centroids=np.array(d['centroids'])
    assert normals.shape==centroids.shape==(576,3)
    radial=centroids.copy();radial[:,1]=0
    r=np.linalg.norm(radial,axis=1)
    dots=np.sum(normals*radial/r[:,None],axis=1)
    assert np.min(dots)>1-1e-8
    assert np.max(np.abs(normals[:,1]))<1e-8
    assert np.max(np.abs(r-.0714375*math.cos(math.pi/36)))<1e-9
    assert np.isclose(centroids[:,1].min(),1.2192/32)
    assert np.isclose(centroids[:,1].max(),1.2192*(1-1/32))
    assert (acp/'booster_reference.acph5').stat().st_size>0
    cdb=(native/'booster_reference.cdb').read_bytes()
    assert cdb==(acp/'booster_reference.cdb').read_bytes()
    result={
        'status':'native workflow checks passed; production analysis awaits inputs',
        'native_release':'ANSYS 2026 R1.02 / ACP 26.1',
        'thermal':{'run_id':native.name,'evidence_class':'native benchmark with independent analytical check',
            'scope':'synthetic steady annular conduction; not a motor transient',
            'conductivity_W_mK':1,'inner_temperature_C':100,'outer_temperature_C':20,
            'axial_length_m':length,'radial_elements':32,'native_midpoint_C':float(v[0]),
            'analytic_midpoint_C':exact_t,'absolute_temperature_error_K':terr,
            'native_heat_in_W':float(v[1]),'analytic_heat_in_W':exact_q,
            'relative_heat_error':qerr,'relative_heat_imbalance':balance,'passed':True},
        'acp':{'run_id':acp.name,'evidence_class':'native preprocessing',
            'unit_system':d['unit_system'],'nodes':612,'elements':576,
            'minimum_outward_normal_dot_radial':float(dots.min()),
            'has_design_layup':False,'passed':True},
        'limitations':['No pressure/damage solve or actual transient heating history.',
            'CDWRITE retains one attribute warning. Thermal solution has zero errors; imported reference nodes, elements, units, dimensions and normals pass. Dummy isotropic material/section deliberately excluded from ACP.',
            'No composite layer thickness, cohesive calibration or production mesh/increment convergence established.'],
        'evidence_sha256':{str(p.relative_to(ROOT)):digest(p) for folder in (native,acp) for p in sorted(folder.iterdir()) if p.is_file()}}
    (ROOT/'validation/native_preflight.json').write_text(json.dumps(result,indent=2)+'\n')
    (ROOT/'docs/native-checks.tex').write_text(r'''ANSYS Mechanical APDL 2026 R1.02 solved a synthetic steady conduction
benchmark using the booster liner radii, a \SI{1}{mm} axial slice,
$k=\SI{1}{W/(m.K)}$, and inner/outer temperatures of
\SI{100}{\celsius}/\SI{20}{\celsius}. These are verification inputs, not the
phenolic properties or firing boundary conditions. With 32 radial elements,
the native midpoint temperature is \SI{59.07}{\celsius} and heat flow is
\SI{5.400}{W}. They agree with
\[
T(r)=T_i+(T_o-T_i)\frac{\ln(r/r_i)}{\ln(r_o/r_i)},\qquad
Q=\frac{2\pi kL(T_i-T_o)}{\ln(r_o/r_i)}
\]
to better than 0.01\%, and the heat reactions balance. This checks the solver
and units; it does not validate transient heating, ablation or damage.

ACP 26.1 obtained a licence, imported the native reference CDB, and saved an
editable ACP reference project. The accepted import explicitly uses
MKS units. All 612 nodes and 576 shell elements are retained; dimensions and
outward surface normals pass independent checks. An axial reference rosette
is defined. No design plies or material allowables have been assigned.

The MAPDL CDB export retains one attribute warning. The thermal solve has
zero errors, and the imported reference mesh passed the checks above. The
temporary isotropic section is deliberately excluded from ACP. Earlier
failed script probes and the initially undefined-unit import are retained
as superseded records, not counted as accepted models.
''')
    print(json.dumps({k:v for k,v in result.items() if k!='evidence_sha256'},indent=2))

if __name__=='__main__':
    main()
