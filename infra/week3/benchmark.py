#!/usr/bin/env python3
"""Sequential matched comparison. No scaling policies are active during this run."""
import json
from pathlib import Path
import subprocess
import sys
HERE=Path(__file__).resolve().parent

def run(script,*args):
 subprocess.run([sys.executable,str(HERE/script),*map(str,args)],check=True)

for phase in ['baseline','pool','optimized']:
 print('PHASE',phase,flush=True)
 run('experiment.py','phase',phase)
 if phase=='baseline':run('verify.py','baseline')
 run('observe.py','start')
 for rps in [200,400,600,800,1000,1200]:
  run('loadgen.py','run',rps,40,phase)
  result=json.loads((HERE/'evidence'/f'vpc-{phase}-{rps}.json').read_text())
  totals=result['summary']['totals']
  if totals['failure']/max(1,totals['sent'])>0.05:
   print('No higher stage: observed HTTP/transport failure exceeds 5%.',flush=True);break
 run('observe.py','collect',phase)
 run('experiment.py','metrics',phase)
print('MATCHED_COMPARISON_COMPLETE',flush=True)
