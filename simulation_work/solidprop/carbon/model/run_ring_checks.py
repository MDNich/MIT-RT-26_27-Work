"""Finite explicit ring cases; archive numerical terminations and read converged prefixes."""
import subprocess,sys,json,shutil,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1]
for tag in sys.argv[1:]:
    runtime=root/'.runtime'/tag
    if runtime.exists():
        if not (runtime/'terminal.json').exists():raise RuntimeError('Existing uncertain or active run: '+tag)
        if not (root/'runs'/tag/'terminal.json').exists():raise RuntimeError('Wait for verified source archive: '+tag)
        failed=json.loads((runtime/'terminal.json').read_text(encoding='utf-8-sig'))['exit_code']!=0
    else:
        p=subprocess.run([sys.executable,str(root/'model/run_ring_cases.py'),tag]);failed=p.returncode!=0
    if failed:
        if not (runtime/'terminal.json').exists():raise RuntimeError('Uncertain native outcome: '+tag)
        receipt=json.loads((runtime/'terminal.json').read_text(encoding='utf-8-sig'))
        error=(runtime/'case.err').read_text()
        assert receipt['state']=='exited' and receipt['exit_code']!=0
        assert ('Solution not converged' in error or 'highly distorted' in error) and '999999' in error
        post=tag+'_post';dest=root/'configs/ring_revision_20261204'/post;dest.mkdir(exist_ok=False)
        hashes={}
        for ext in ['rst','db']:
            source=runtime/('case.'+ext);target=dest/('source.'+ext);shutil.copy2(source,target)
            hashes[source.name]=hashlib.sha256(source.read_bytes()).hexdigest()
            assert hashlib.sha256(target.read_bytes()).hexdigest()==hashes[source.name]
        meta=json.loads((runtime/'case_metadata.json').read_text());meta.update(source_solve=tag,
            source_exit_code=receipt['exit_code'],converged_frames_only=True,unconverged_debug_substep_excluded=999999,
            source_binary_sha256=hashes)
        (dest/'case_metadata.json').write_text(json.dumps(meta,indent=2)+'\n')
        original=(runtime/'model.inp').read_text();commands=original[original.index('/POST1\n'):]
        (dest/'model.inp').write_text('/BATCH\nRESUME,source,db\n/POST1\nFILE,source,rst\n'+commands)
        subprocess.run([sys.executable,str(root/'model/run_ring_cases.py'),post],check=True)
