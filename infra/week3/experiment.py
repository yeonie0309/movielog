#!/usr/bin/env python3
"""Phase deployment and real, non-secret observation for the approved lab."""
import base64
import json
import shlex
import sys
import time
from datetime import datetime, timezone
import cloud

aws, lab = cloud.aws, cloud.lab
EVIDENCE = cloud.HERE / 'evidence'

def group():
    return aws('autoscaling','describe-auto-scaling-groups',{'AutoScalingGroupNames':[lab.state['asg']]})['AutoScalingGroups'][0]

def snapshot(label):
    g=group()
    data={'at':datetime.now(timezone.utc).isoformat(),'group':g,
          'targets':aws('elbv2','describe-target-health',{'TargetGroupArn':lab.state['tg']})['TargetHealthDescriptions'],
          'activities':aws('autoscaling','describe-scaling-activities',{'AutoScalingGroupName':lab.state['asg'],'MaxRecords':20})['Activities'],
          'alarms':aws('cloudwatch','describe-alarms',{'AlarmNamePrefix':'TargetTracking-'+lab.state['asg']})['MetricAlarms']}
    (EVIDENCE/f'snapshot-{label}.json').write_text(json.dumps(data,indent=2,default=str))
    print(json.dumps({'at':data['at'],'desired':g['DesiredCapacity'],'instances':len(g['Instances']),
                      'healthy':sum(x['TargetHealth']['State']=='healthy' for x in data['targets']),
                      'alarms':[{ 'name':a['AlarmName'],'state':a['StateValue']} for a in data['alarms']]}))

def phase(name):
    pool={'baseline':10,'pool':20,'optimized':20,'scaling':15}[name]
    image=(lab.state['final_image'] if name=='scaling' and lab.state.get('final_image') else lab.state['repo']+':'+('infra3-baseline' if name in ('baseline','pool') else 'infra3-optimized'))
    g=group()
    if name=='scaling':
        maximum=json.loads((EVIDENCE/'mysql-contract-optimized.json').read_text())['maxConnections']
        if 3*pool+10>maximum:raise RuntimeError('Insufficient DB connection headroom for three nodes')
    if len(g['Instances'])!=2:raise RuntimeError('Matched benchmark requires exactly two app instances')
    lab.parameter('db-pool-limit',str(pool));lab.parameter('image',image)
    for i in g['Instances']:
        lab.remote(i['InstanceId'],['bash /opt/umc/swap.sh'])
        lab.wait_target(i['InstanceId'],'healthy')
    snapshot(name)

def ready(_=''):
    targets=aws('elbv2','describe-target-health',{'TargetGroupArn':lab.state['tg']})['TargetHealthDescriptions']
    if sum(t['TargetHealth']['State']=='healthy' for t in targets)!=2:
        raise RuntimeError('Two healthy targets required before enabling ELB health checks')
    aws('autoscaling','update-auto-scaling-group',{'AutoScalingGroupName':lab.state['asg'],'HealthCheckType':'ELB','HealthCheckGracePeriod':180,'DefaultInstanceWarmup':120})
    snapshot('ready-elb')

def faults(mode):
    if mode not in ('cpu','memory'):raise ValueError('cpu|memory')
    g=group()
    if len(g['Instances'])!=2:raise RuntimeError('Fault starts with two instances; max remains three')
    encoded=base64.b64encode((cloud.HERE/'stress.py').read_bytes()).decode()
    for i in g['Instances']:
        commands=['set -eu','echo '+encoded+' | base64 -d > /opt/umc/stress.py',
                  'systemd-run --unit=infra3-'+mode+' --property=RuntimeMaxSec=660 --property=MemoryMax=520M --property=OOMScoreAdjust=500 /usr/bin/python3 /opt/umc/stress.py '+mode]
        lab.remote(i['InstanceId'],commands)
    snapshot(mode+'-start')

def stop_faults():
    for i in group()['Instances']:
        lab.remote(i['InstanceId'],['for unit in infra3-cpu.service infra3-memory.service; do if systemctl is-active --quiet "$unit"; then systemctl stop "$unit"; fi; done'])

def metrics(label):
    now=int(time.time()); start=now-3600
    queries=[]
    for n,namespace,metric,dimensions,stat in [
        ('cpu','AWS/EC2','CPUUtilization',[{'Name':'AutoScalingGroupName','Value':lab.state['asg']}],'Average'),
        ('memory','CWAgent','mem_used_percent',[{'Name':'AutoScalingGroupName','Value':lab.state['asg']}],'Average'),
        ('dbconnections','AWS/RDS','DatabaseConnections',[{'Name':'DBInstanceIdentifier','Value':lab.state['db_id']}],'Maximum'),
        ('dbcpu','AWS/RDS','CPUUtilization',[{'Name':'DBInstanceIdentifier','Value':lab.state['db_id']}],'Average')]:
        queries.append({'Id':n,'MetricStat':{'Metric':{'Namespace':namespace,'MetricName':metric,'Dimensions':dimensions},'Period':60,'Stat':stat},'ReturnData':True})
    data=aws('cloudwatch','get-metric-data',{'StartTime':start,'EndTime':now,'MetricDataQueries':queries})
    (EVIDENCE/f'cloudwatch-{label}.json').write_text(json.dumps(data,indent=2))
    print({x['Id']:len(x['Values']) for x in data['MetricDataResults']})

if __name__=='__main__':
    action=sys.argv[1]
    {'phase':phase,'snapshot':snapshot,'fault':faults,'metrics':metrics,'stop':lambda _:stop_faults(),'ready':ready}[action](sys.argv[2] if len(sys.argv)>2 else '')
