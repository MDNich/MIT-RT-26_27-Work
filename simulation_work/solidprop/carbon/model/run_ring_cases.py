"""Serial native dispatch with terminal/exit checks. Explicit case IDs only."""
import sys,subprocess,json,shutil,hashlib,time,os
from pathlib import Path
root=Path(__file__).resolve().parents[1]
for tag in sys.argv[1:]:
 if shutil.disk_usage(root).free<250e9:raise RuntimeError('Host reserve below 250 GB')
 if (root/'.runtime'/tag).exists():raise RuntimeError('Run exists; reconcile before any new launch: '+tag)
 script="& '\\\\Mac\\Home\\Developer\\MIT-RT-26_27-Work\\simulation_work\\solidprop\\carbon\\model\\launch_ring_revision.ps1' -RunId "+tag
 kind='acp' if (root/'configs/ring_revision_20261204'/tag/'model.py').exists() else 'mapdl'
 script+=' -Kind '+kind
 print('DISPATCH',tag,flush=True)
 p=subprocess.run([sys.executable,str(root/'model/guest_command.py'),'--current-user','--timeout',str(int(os.environ.get('CARBON_GUEST_TIMEOUT_S','5400')))],input=script,text=True,capture_output=True)
 print(p.stdout,p.stderr,flush=True)
 runtime=root/'.runtime'/tag;terminal=runtime/'terminal.json'
 if not terminal.exists():raise RuntimeError('Uncertain launch/termination; reconcile '+tag)
 receipt=json.loads(terminal.read_text(encoding='utf-8-sig'))
 dest=root/'runs'/tag
 dest.mkdir(exist_ok=False)
 # Preserve native results and human-readable evidence, omit redundant solver scratch.
 for f in runtime.iterdir():
  if f.is_file() and (f.suffix.lower() in {'.db','.inp','.cdb','.csv','.json','.out','.err','.txt','.log','.rth','.rst','.acph5','.py'}):
   shutil.copy2(f,dest/f.name)
   assert hashlib.sha256(f.read_bytes()).digest()==hashlib.sha256((dest/f.name).read_bytes()).digest()
 if p.returncode or receipt['exit_code']!=0:raise RuntimeError('Native run failed: '+tag)
 if kind=='acp':assert json.loads((dest/'receipt.json').read_text())['passed']
 print('ARCHIVED',tag,flush=True)
 time.sleep(2)
