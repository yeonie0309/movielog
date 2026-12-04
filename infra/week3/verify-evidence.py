#!/usr/bin/env python3
"""Validate completion claims against actual retained runs, not implementation mocks."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,re,sys
H=Path(__file__).resolve().parent;E=H/'evidence'
previous=json.loads((E/'verification.json').read_text()) if (E/'verification.json').exists() else {}
log=(E/'backend-tests-final.txt').read_text();assert 'tests 84' in log and 'pass 84' in log and 'fail 0' in log
assert 'Ran 6 tests' in (E/'config-tests.txt').read_text() and 'OK' in (E/'config-tests.txt').read_text()
contracts={mode:json.loads((E/f'mysql-contract-{mode}.json').read_text()) for mode in ['baseline','optimized']}
for c in contracts.values():
 assert c['duplicate']=={'status':409,'code':'RATING409_1'}
 assert c['secondWrite']=={'status':409,'code':'FAVORITE409_1'}
 assert c['missing']=={'status':404,'code':'MEMBER404_1'}
 assert c['rolledBackRatingCount']==0 and c['syntheticTestRowsRemoved'] is True
assert contracts['baseline']['operationCount']['total']==9 and contracts['optimized']['operationCount']['total']==6
assert 3*15+10<=contracts['optimized']['maxConnections']
measure=json.loads((E/'measurement-summary.json').read_text());assert len(measure['rows'])==17
for row in measure['rows']:
 raw=json.loads((E/f"vpc-{row['phase']}-{row['targetRps']}.json").read_text())
 assert row['totals']==raw['summary']['totals'] and row['p99Ms']==raw['summary']['percentiles']['p99']
 assert row['sampleCount']>=15
historic=json.loads((H.parent/'week2/evidence/vpc-load-800.json').read_text());assert historic['summary']['percentiles']['p99']==1956
scaling=json.loads((E/'scaling-summary.json').read_text());assert set(scaling)=={'cpu','memory'}
for mode,r in scaling.items():
 t=r['totals'];assert t['sent']==t['success']==18000 and t['failure']==t['dropped']==0
 assert r['fullDurationSeconds']>=599 and r['expandedToThreeHealthy']
 assert any(a['StatusCode']=='Successful' for a in r['alarmDrivenActivities'])
 assert max(x['value'] for x in r['metrics'][mode])>(60 if mode=='cpu' else 70)
 assert any(a['state']=='ALARM' for snap in r['snapshots'] for a in snap['alarmStates'])
post=json.loads((E/'vpc-postfix-800.json').read_text())['summary']['totals'];assert post['success']==30254 and post['failure']==0
inventory=json.loads((E/'final-inventory.json').read_text());assert inventory['allOwnedExecutionResourcesRemoved'] and not any(inventory['remaining'].values())
assert inventory['freePlanMaintained'] and inventory['defaultVpcAndSubnetsNotDeleted']
assert json.loads((E/'secret-check.json').read_text())['passed']
photos=sorted(E.glob('*.jpg'));expected=18 if previous.get('pullRequestUrl') else 17
assert len(photos)==expected,(len(photos),expected)
manifest=[]
for p in photos:
 raw=p.read_bytes();assert raw[:2]==b'\xff\xd8' and len(raw)>10000
 manifest.append({'file':p.name,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'savedAt':datetime.fromtimestamp(p.stat().st_mtime,timezone.utc).isoformat()})
(E/'screenshot-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
report={**previous,'checkedAt':datetime.now(timezone.utc).isoformat(),'backendTestsPassed':84,'infraConfigTestsPassed':6,
 'realMysqlContractAndRollbackPassed':True,'sqlStatements':{'before':9,'after':6},'matchedBenchmarkStages':17,
 'cpu':{'requests':18000,'failure':0,'dropped':0,'p99Ms':scaling['cpu']['p99Ms'],'alarmDrivenHealthyThree':True},
 'memory':{'requests':18000,'failure':0,'dropped':0,'p99Ms':scaling['memory']['p99Ms'],'alarmDrivenHealthyThree':True},
 'postKeepAliveCheck':{'requests':30254,'failure':0,'dropped':post['dropped']},
 'ownedExecutionResourcesRemoved':True,'freePlanMaintained':True,'secretValueScanPassed':True,
 'screenshotCount':len(photos),'originalNotionModified':False,'umcSubmitted':False,
 'limitations':['Single sequential benchmark; generator drops prevent absolute server capacity claims.','Original ALB502 retained; TCP root cause not conclusively proven.','CloudWatch historical metrics remain under AWS retention.']}
(E/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
