"""Check archived source hashes and record the actual engine/environment."""
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
provenance = json.loads((root/'inputs/provenance.json').read_text())
for name, expected in provenance['inputs'].items():
    assert hashlib.sha256((root/'inputs'/name).read_bytes()).hexdigest() == expected, name
jar = Path(sys.argv[1]).resolve()
engine = {'jar_name':jar.name, 'jar_sha256':hashlib.sha256(jar.read_bytes()).hexdigest(),
          'python':sys.version, 'platform':platform.platform(),
          'java':subprocess.run(['java','-version'],capture_output=True,text=True,check=True).stderr,
          'plot_backend':'Matplotlib PGF, pdfLaTeX, text.usetex=True, Latin Modern serif',
          'template':'MIT-RT-Simulation-Requests/development_docs/openrocket/triangular-leading-edge-implementation/slides/triangular-leading-edge-slides_source.zip'}
(root/'results/engine.json').write_text(json.dumps(engine,indent=2)+'\n')
