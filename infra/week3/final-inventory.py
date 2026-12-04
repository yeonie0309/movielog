#!/usr/bin/env python3
"""Read-only verification of owned-resource cleanup. Does not delete anything."""
from datetime import datetime,timezone
import json
import subprocess
import cloud

aws,s=cloud.aws,cloud.lab.state
prefix=cloud.lab.PREFIX
missing=['NoSuchEntity','RepositoryNotFoundException','TargetGroupNotFound','InvalidLaunchTemplateId.NotFound']
def exists(service,operation,data):
 try:aws(service,operation,data);return True
 except RuntimeError as e:
  if any(code in str(e) for code in missing):return False
  raise

remaining={}
remaining['ec2']=[i['InstanceId'] for r in aws('ec2','describe-instances',{'Filters':[{'Name':'tag:Project','Values':[prefix]},{'Name':'instance-state-name','Values':['pending','running','stopping','stopped','shutting-down']}]})['Reservations'] for i in r['Instances']]
remaining['ebs']=[v['VolumeId'] for v in aws('ec2','describe-volumes',{'Filters':[{'Name':'tag:Project','Values':[prefix]}]})['Volumes']]
remaining['rds']=[d['DBInstanceIdentifier'] for d in aws('rds','describe-db-instances')['DBInstances'] if d['DBInstanceIdentifier']==s['db_id']]
remaining['alb']=[d['LoadBalancerArn'] for d in aws('elbv2','describe-load-balancers')['LoadBalancers'] if d['LoadBalancerArn']==s['alb']]
remaining['asg']=[g['AutoScalingGroupName'] for g in aws('autoscaling','describe-auto-scaling-groups',{'AutoScalingGroupNames':[s['asg']]})['AutoScalingGroups']]
remaining['launchTemplates']=[x['LaunchTemplateId'] for x in aws('ec2','describe-launch-templates',{'Filters':[{'Name':'tag:Project','Values':[prefix]}]})['LaunchTemplates']]
remaining['securityGroups']=[g['GroupId'] for g in aws('ec2','describe-security-groups',{'Filters':[{'Name':'tag:Project','Values':[prefix]}]})['SecurityGroups']]
remaining['ssmParameters']=[p['Name'] for p in aws('ssm','describe-parameters',{'ParameterFilters':[{'Key':'Name','Option':'BeginsWith','Values':[cloud.PARAM_PREFIX]}]})['Parameters']]
remaining['targetGroups']=[s['tg']] if exists('elbv2','describe-target-groups',{'TargetGroupArns':[s['tg']]}) else []
remaining['ecrRepositories']=[prefix+'-app'] if exists('ecr','describe-repositories',{'repositoryNames':[prefix+'-app']}) else []
remaining['roles']=[name for name in [s['role'],s['loadgen_role']] if exists('iam','get-role',{'RoleName':name})]
remaining['instanceProfiles']=[name for name in [s['instance_profile'],s['loadgen_role']] if exists('iam','get-instance-profile',{'InstanceProfileName':name})]
remaining['alarms']=[a['AlarmName'] for a in aws('cloudwatch','describe-alarms',{'AlarmNamePrefix':'TargetTracking-'+s['asg']})['MetricAlarms']]
remaining['rdsSnapshots']=[x['DBSnapshotIdentifier'] for x in aws('rds','describe-db-snapshots',{'DBInstanceIdentifier':s['db_id']})['DBSnapshots']]
plan=subprocess.check_output(['aws','freetier','get-account-plan-state','--profile',cloud.lab.PROFILE,'--region','us-east-1','--query','accountPlanType','--output','text'],text=True).strip()
vpcs=aws('ec2','describe-vpcs',{'VpcIds':[s['vpc']]})['Vpcs']
subnets=aws('ec2','describe-subnets',{'SubnetIds':[x['id'] for x in s['subnets']]})['Subnets']
network_preserved=len(vpcs)==1 and len(subnets)==len(s['subnets']) and all(x['State']=='available' and x['VpcId']==s['vpc'] for x in subnets)
report={'checkedAt':datetime.now(timezone.utc).isoformat(),'remaining':remaining,'allOwnedExecutionResourcesRemoved':not any(remaining.values()),'freePlanMaintained':plan=='FREE','pastCloudWatchMetricsFollowAwsRetention':True,'defaultVpcAndSubnetsNotDeleted':network_preserved}
(cloud.HERE/'evidence/final-inventory.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
if any(remaining.values()):raise SystemExit('Owned resources remain; do not claim cleanup complete')
