"""Build the final main-case publication from completed evidence only.

The user skipped both forward refinements. This script never dispatches ANSYS.
It verifies the existing native exports, builds the deck and isolated source
bundle, then leaves final visual review and publication to the operator.
"""
from pathlib import Path
import os,sys,json,subprocess,zipfile,datetime,hashlib
ROOT=Path(__file__).resolve().parents[1]
PYTHON=sys.executable
READER_PY=ROOT.parents[1]/'avionics/powerboardsim/2/.runtime/venv/bin/python'
assert READER_PY.is_file(),READER_PY
ENV=os.environ.copy();ENV['PATH']='/Library/TeX/texbin:'+ENV.get('PATH','')
POPPLER=Path('/Users/mdn/.cache/codex-runtimes/codex-primary-runtime/dependencies/bin/override/pdftoppm')
reg=json.loads((ROOT/'validation/forward_ring_registry.json').read_text())
primary=reg['primary_cases'];controls=reg['selected_controls']
assert len(primary)==6 and controls==[]
assert set(reg['skipped_controls'])=={'forward_5_al_mesh_001','forward_5_al_time_001'}
def run(argv,cwd=ROOT):
    print('RUN',' '.join(map(str,argv)),flush=True)
    subprocess.run(list(map(str,argv)),cwd=cwd,env=ENV,check=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for tag in primary:
    p=ROOT/'runs'/tag
    terminal=json.loads((p/'terminal.json').read_text(encoding='utf-8-sig'))
    assert terminal['exit_code']==0
    for item in terminal['inputs']:assert sha(p/item['name']).upper()==item['sha256']
    receipt=json.loads((ROOT/'validation/forward_gap_decoded'/tag/'reader_receipt.json').read_text())
    assert sha(p/'case.rst')==receipt['source_RST_sha256']
run([READER_PY,'model/verify_forward_gap_exports.py'])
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
