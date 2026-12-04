#!/usr/bin/env python3
"""Compare intended text artifacts against current lab secrets without printing values."""
import json,re
from pathlib import Path

root=Path(__file__).resolve().parents[2];here=Path(__file__).resolve().parent
state=json.loads((here/'.local/state.json').read_text())
secrets=[value.encode() for key,value in state.items() if isinstance(value,str) and ('password' in key or 'secret' in key) and len(value)>12]
paths=[root/'.gitignore']+list((root/'movie-backend/src').rglob('*.ts'))+list((root/'movie-backend/test').rglob('*.cjs'))+[root/'movie-backend/package.json',root/'movie-backend/package-lock.json']
paths += [p for p in here.rglob('*') if p.is_file() and '.local' not in p.parts and '__pycache__' not in p.parts and p.suffix not in ['.jpg','.png','.pyc']]
failures=[]
for path in paths:
 raw=path.read_bytes()
 if any(value in raw for value in secrets):failures.append(str(path.relative_to(root)))
 if re.search(rb'(?:AKIA|ASIA)[A-Z0-9]{16}|-----BEGIN (?:RSA |EC )?PRIVATE KEY-----',raw):failures.append(str(path.relative_to(root)))
 if re.search(rb'eyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}',raw):failures.append(str(path.relative_to(root)))
report={'passed':not failures,'checkedTextFiles':len(paths),'comparedAgainstCurrentLabSecretCount':len(secrets),'secretValuesPrinted':False,'privateLocalDirectoryExcluded':True,'findings':sorted(set(failures))}
(here/('evidence/secret-check.json' if secrets else 'evidence/secret-check-post-cleanup.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
if failures:raise SystemExit('Review findings; do not publish')
