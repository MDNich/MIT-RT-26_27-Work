"""Read converged frames of a terminated CZM run; never use debug substep 999999."""
import sys,json,shutil,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1];src=sys.argv[1];tag=sys.argv[2]
p=root/'configs/first_run'/tag;p.mkdir(exist_ok=True)
assert not any(p.iterdir()), "Preserve existing postprocessing inputs"
s=root/'.runtime'/src
term=json.loads((s/'terminal.json').read_text(encoding='utf-8-sig'))
assert term['state']=='exited'
error_text=(s/'case.err').read_text()
assert ('Solution not converged' in error_text or 'highly distorted' in error_text) and '999999' in error_text
for ext in ['rst','db']:shutil.copy2(s/('case.'+ext),p/('source.'+ext))
text=(s/'model.inp').read_text();post=text[text.index('/POST1\n'):]
post=post.replace('*GET,tm,ACTIVE,0,SET,TIME','*GET,substep,ACTIVE,0,SET,SBST\n*IF,substep,NE,999999,THEN\n*GET,tm,ACTIVE,0,SET,TIME').replace("(6(E24.16,','))\nALLSEL","(6(E24.16,','))\n*ENDIF\nALLSEL")
post=post[:post.index('CMSEL,S,COHESIVE\nETABLE,REFL')]+ 'ALLSEL,ALL\nFINISH\n/EXIT,NOSAVE\n'
(p/'model.inp').write_text('/BATCH\nRESUME,source,db\n/POST1\nFILE,source,rst\n'+post)
meta=json.loads((s/'case_metadata.json').read_text());meta.update(source_solve=src,source_exit_code=term['exit_code'],converged_frames_only=True,unconverged_debug_substep_excluded=999999)
(p/'case_metadata.json').write_text(json.dumps(meta,indent=2)+'\n')
