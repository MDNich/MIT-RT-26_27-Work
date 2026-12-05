"""One bounded continuation of the explicit forward comparison, never a scheduler.

Wait for the existing six-case queue's audited boundary; run the two selected
controls and native decoder check once. Prepare publication files for human
visual review, without committing or publishing them.
"""
from pathlib import Path
import os,sys,json,subprocess,time,zipfile,datetime,hashlib
ROOT=Path(__file__).resolve().parents[1]
PYTHON=sys.executable
READER_PY=ROOT.parents[1]/'avionics/powerboardsim/2/.runtime/venv/bin/python'
# ROOT is .../simulation_work/solidprop/carbon; environment is read-only reuse.
assert READER_PY.is_file(),READER_PY
ENV=os.environ.copy();ENV['PATH']='/Library/TeX/texbin:'+ENV.get('PATH','');ENV['CARBON_GUEST_TIMEOUT_S']='5400'
POPPLER=Path('/Users/mdn/.cache/codex-runtimes/codex-primary-runtime/dependencies/bin/override/pdftoppm')
reg=json.loads((ROOT/'validation/forward_ring_registry.json').read_text());primary=reg['primary_cases'];controls=reg['selected_controls']
assert len(primary)==6 and controls==['forward_5_al_mesh_001','forward_5_al_time_001']
def run(argv,cwd=ROOT):
    print('RUN',' '.join(map(str,argv)),flush=True)
    subprocess.run(list(map(str,argv)),cwd=cwd,env=ENV,check=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
deadline=time.monotonic()+3*3600
while True:
    for tag in primary:
        p=ROOT/'.runtime'/tag/'terminal.json'
        if p.exists():assert json.loads(p.read_text(encoding='utf-8-sig'))['exit_code']==0,tag
    try:accepted={r['run'] for r in json.loads((ROOT/'validation/forward_ring_results.json').read_text())['cases']}
    except json.JSONDecodeError:accepted=set()
    if set(primary)<=accepted:break
    if time.monotonic()>deadline:raise RuntimeError('Primary queue not fully audited; reconcile, do not relaunch')
    time.sleep(10)
print('PRIMARY AUDITED BOUNDARY',flush=True)
# Audit the already-used cohesive law before interpreting engineering results.
run([PYTHON,'model/run_ring_cases.py','cohesive_output_verify_001'])
run([PYTHON,'model/audit_cohesive_verification.py'])
# Explicit native readback check, then the two already prepared controls.
run([PYTHON,'model/run_ring_cases.py','forward_gap_verify_001'])
run([PYTHON,'model/verify_forward_gap_decode.py','forward_gap_verify_001'])
for tag in primary:
    p=ROOT/'validation/forward_gap_decoded'/tag/'reader_receipt.json'
    if not p.exists():run([READER_PY,'model/extract_forward_gap.py',tag])
    else:
        v=json.loads(p.read_text());assert sha(ROOT/'runs'/tag/'case.rst')==v['source_RST_sha256']
for tag in controls:
    run([PYTHON,'model/run_forward_cases.py',tag])
    run([READER_PY,'model/extract_forward_gap.py',tag])
no=json.loads((ROOT/'validation/ring_revision_results.json').read_text())
onset_tags=[r['run'] for r in no['primary_cases']+no['controls'] if 'pilot' not in r['run']]+primary+controls
run([READER_PY,'model/extract_cohesive_initiation.py',*onset_tags])
run([PYTHON,'model/audit_cohesive_verification.py','--finalize'])
run([PYTHON,'model/make_end_ring_tables.py'])
run([PYTHON,'model/make_end_ring_figures.py'])
for _ in range(2):run(['pdflatex','-interaction=nonstopmode','-halt-on-error','end-ring-slides.tex'],ROOT/'docs')
run([PYTHON,'model/package_end_ring_revision.py'])
stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
review=ROOT/'.runtime'/('end_ring_review_'+stamp);review.mkdir()
run([POPPLER,'-scale-to','1500','-png',ROOT/'docs/end-ring-slides.pdf',review/'page'])
bundle=review/'isolated_bundle';bundle.mkdir()
with zipfile.ZipFile(ROOT/'docs/end-ring-slides-source.zip') as z:z.extractall(bundle)
run([PYTHON,'model/make_first_run_figures.py'],bundle)
run([PYTHON,'model/make_end_ring_tables.py'],bundle)
run([PYTHON,'model/make_end_ring_figures.py'],bundle)
for _ in range(2):run(['pdflatex','-interaction=nonstopmode','-halt-on-error','end-ring-slides.tex'],bundle/'docs')
run([POPPLER,'-scale-to','1500','-png',bundle/'docs/end-ring-slides.pdf',review/'isolated-page'])
pages=sorted(review.glob('page-*.png'));other=sorted(review.glob('isolated-page-*.png'));assert len(pages)==len(other)==6
checks=[{'page':i+1,'main_png_sha256':sha(a),'isolated_png_sha256':sha(b),'identical':sha(a)==sha(b)} for i,(a,b) in enumerate(zip(pages,other))]
assert all(c['identical'] for c in checks),'Rendered source rebuild differs; inspect before publication'
for log in [ROOT/'docs/end-ring-slides.log',bundle/'docs/end-ring-slides.log']:
    text=log.read_text();assert 'Overfull' not in text and 'Underfull' not in text and 'LaTeX Warning:' not in text,log
receipt={'prepared_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pdf_sha256':sha(ROOT/'docs/end-ring-slides.pdf'),'source_zip_sha256':sha(ROOT/'docs/end-ring-slides-source.zip'),'review_directory':str(review),'isolated_source_rebuild':checks,'latex_log_warnings':0,'visually_reviewed':False,'published':False}
(ROOT/'validation/end_ring_publication_preparation.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('READY FOR VISUAL REVIEW',review,flush=True)
