"""Regenerate the recovery atmosphere from the exact native iteration 6 options."""
from pathlib import Path
import hashlib
import json
import os
import subprocess

ROOT=Path(__file__).resolve().parents[1]
JAR=Path(os.environ.get('OR_JAR','/Users/mdn/Developer/ActiveControl_MIT_RktTeam/clone/openrocket/build/libs/OpenRocket-MIT-v6.6.jar'))
assert hashlib.sha256(JAR.read_bytes()).hexdigest()=='17ecb4e2b85839dbcc31e6714b1c2caa61cf9f4426f8dc6d6a0a9f00e5836427'
work=ROOT/'work/atmosphere'
work.mkdir(parents=True,exist_ok=True)
quiet=work/'logback.xml'
quiet.write_text('<configuration><root level="ERROR"/></configuration>\n')
subprocess.run(['javac','-cp',str(JAR),'-d',str(work),str(ROOT/'source/NativeRecovery.java')],check=True)
subprocess.run(['java','-XX:ActiveProcessorCount=1','-XX:+UseSerialGC','-Djava.awt.headless=true',
    f'-Dlogback.configurationFile={quiet}','-cp',os.pathsep.join([str(work),str(JAR)]),
    'NativeRecovery',str(ROOT),'unused','unused','.05','atmosphere'],check=True)
path=ROOT/'inputs/provenance.json'
provenance=json.loads(path.read_text())
provenance['inputs']['native-atmosphere.csv']=hashlib.sha256((ROOT/'inputs/native-atmosphere.csv').read_bytes()).hexdigest()
path.write_text(json.dumps(provenance,indent=2)+'\n')
