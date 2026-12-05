"""Run only explicit finite forward-ring cases, auditing each before the next."""
from pathlib import Path
import subprocess,sys,json
ROOT=Path(__file__).resolve().parents[1]
registry=json.loads((ROOT/'validation/forward_ring_registry.json').read_text())
allowed=set(registry['primary_cases']+registry.get('selected_controls',[]))
for tag in sys.argv[1:]:
    assert tag in allowed,tag
    subprocess.run([sys.executable,str(ROOT/'model/run_ring_cases.py'),tag],check=True,cwd=ROOT)
    subprocess.run([sys.executable,str(ROOT/'model/audit_forward_results.py')],check=True,cwd=ROOT)
