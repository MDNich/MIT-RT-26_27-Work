"""After native batches complete, recover both ensembles, audit and render four PDFs."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
def recovery(mean):
    subprocess.run([sys.executable,str(ROOT/'source/recovery.py'),
                    '--input',f'scenarios/{mean}fts/results/native-ascents.jsonl',
                    '--output',f'scenarios/{mean}fts/results/landing-results.jsonl'],check=True)
with ThreadPoolExecutor(max_workers=2) as pool:
    list(pool.map(recovery,[20,25]))
subprocess.run([sys.executable,str(ROOT/'source/validate.py')],check=True)
# Matplotlib/TeX rendering is serialized to keep cache writes isolated.
for mean in [20,25]:
    subprocess.run([sys.executable,str(ROOT/'source/plot_dispersion.py'),'--mean',str(mean)],check=True)
print('Four PDF plots rendered; inspect final previews before delivery.',flush=True)
