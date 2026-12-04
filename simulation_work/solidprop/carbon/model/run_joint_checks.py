"""Finite named controls; preserve terminated paths and postprocess converged states only."""
import subprocess,sys,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
for tag in sys.argv[1:]:
 p=subprocess.run([sys.executable,str(root/'model/run_first_cases.py'),tag])
 if p.returncode:
  runtime=root/'.runtime'/tag
  if not (runtime/'terminal.json').exists():raise RuntimeError('Uncertain native outcome: '+tag)
  r=json.loads((runtime/'terminal.json').read_text(encoding='utf-8-sig'))
  error=(runtime/'case.err').read_text()
  assert r['state']=='exited' and r['exit_code']!=0
  assert ('Solution not converged' in error or 'highly distorted' in error) and '999999' in error
  post=tag+'_post'
  subprocess.run([sys.executable,str(root/'model/prepare_partial_post.py'),tag,post],check=True)
  subprocess.run([sys.executable,str(root/'model/run_first_cases.py'),post],check=True)
