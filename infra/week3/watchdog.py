#!/usr/bin/env python3
"""Local deadline guard for this approved disposable lab; no new permissions/resources."""
import json
from pathlib import Path
import subprocess
import sys
import time

here=Path(__file__).resolve().parent
local=here/'.local'
deadline_file=local/'deadline.json'
if not deadline_file.exists():
    deadline_file.write_text(json.dumps({'deleteByEpoch':time.time()+7200}))
    deadline_file.chmod(0o600)
deadline=json.loads(deadline_file.read_text())['deleteByEpoch']
while time.time()<deadline:
    state=json.loads((local/'state.json').read_text())
    if state.get('cleanup_complete'):
        print('Deadline guard disarmed: cleanup completed.',flush=True);sys.exit(0)
    time.sleep(min(30,max(1,deadline-time.time())))
print('Lab deadline reached; executing previously approved cleanup.',flush=True)
with (local/'deadline-cleanup.log').open('a') as out:
    subprocess.run([sys.executable,str(here/'cloud.py'),'cleanup-start'],stdout=out,stderr=out)
    for _ in range(40):
        subprocess.run([sys.executable,str(here/'cloud.py'),'cleanup-finish'],stdout=out,stderr=out)
        if json.loads((local/'state.json').read_text()).get('cleanup_complete'):break
        time.sleep(30)
