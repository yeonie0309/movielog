#!/usr/bin/env python3
"""Isolated, disposable Infra3 lab. No cloud mutation occurs on import."""
import base64
import json
import os
from pathlib import Path
import sys
import types

HERE = Path(__file__).resolve().parent
LOCAL = HERE / '.local'
LOCAL.mkdir(mode=0o700, exist_ok=True)
PARAM_PREFIX = '/umc/infra3/'
# Reuse reviewed lifecycle operations with an isolated state, IAM and SSM prefix.
source = (HERE.parent / 'week1/manage.py').read_text()
source = source.replace("ROOT = pathlib.Path(__file__).resolve().parent", "ROOT = pathlib.Path(__file__).resolve().parent")
source = source.replace('/umc/app/', PARAM_PREFIX).replace('movielog-infra1', 'movielog-infra3')
source = source.replace('UMC-Infra-week1-disposable', 'UMC-Infra-week3-disposable')
source = source.replace('movielog-infra-app', 'movielog-infra3-app')
source = source.replace("'MaxSize': 4", "'MaxSize': 3")
source = source.replace("'HealthCheckType': 'EC2'", "'HealthCheckType': 'EC2', 'DefaultInstanceWarmup': 120")
source = source.replace("'CpuCredits': 'standard'", "'CpuCredits': 'unlimited'")
source = source.replace("versions[0]['EngineVersion']", "'8.4.7'")
source = source.replace("commands = ['set -euo pipefail', 'cloud-init status", "commands = ['set -euo pipefail', \"trap 'rm -f /opt/umc/init.env' EXIT\", 'cloud-init status")
source = source.replace('cloud-init status --wait || test -x /opt/umc/swap.sh', 'for n in $(seq 1 90); do if test -x /opt/umc/swap.sh && docker info >/dev/null 2>&1; then break; fi; sleep 2; done; test -x /opt/umc/swap.sh')
# Command receipts live in execution logs, not concurrent lifecycle-state writes.
source = source.replace("    state['last_command'] = {'id': command_id, 'instance': instance_id}\n    save()\n", "")
# Initialize on an already-approved ASG app node; never create a separate EC2.
a=source.index('    for attempt in range(48):', source.index('def cluster():'))
b=source.index("    if 'tg' not in state:", a)
source=source[:a]+source[b:]
lab = types.ModuleType('infra3_lifecycle')
lab.__file__ = str(HERE / 'cloud.py')
exec(compile(source, lab.__file__, 'exec'), lab.__dict__)
raw_aws = lab.aws

def aws(service, operation, data=None, **kwargs):
    data = json.loads(json.dumps(data)) if data is not None else None
    if service == 'ec2' and operation == 'run-instances' and data.get('ClientToken', '').endswith('-baseline'):
        raise RuntimeError('Separate initializer EC2 is not authorized; use existing ASG node')
    if service == 'iam' and operation == 'delete-role':
        raw_aws('iam', 'delete-role-policy', {'RoleName': data['RoleName'], 'PolicyName': 'Infra3MemoryMetrics'})
    if service == 'ssm' and operation == 'delete-parameters':
        data['Names'].append(PARAM_PREFIX + 'db-pool-limit')
    if service == 'ec2' and operation == 'authorize-security-group-ingress':
        for p in data['IpPermissions']:
            if p.get('FromPort') == 3000 and 'IpRanges' in p:
                return {}
            if p.get('FromPort') == 80:
                p.pop('IpRanges', None)
                p['UserIdGroupPairs'] = [{'GroupId': lab.state['app_sg']}]
    if service == 'elbv2' and operation == 'create-target-group':
        data['HealthCheckPath'] = '/health/live'
    if service == 'elbv2' and operation == 'create-load-balancer':
        data['Scheme'] = 'internal'
    if service == 'elbv2' and operation == 'create-rule':
        data['Conditions'] = [{'Field': 'path-pattern', 'PathPatternConfig': {'Values': [
            '/health', '/health/live', '/members', '/auth/login', '/movie-records']}}]
    if service == 'ec2' and operation == 'create-launch-template':
        data['LaunchTemplateData']['Monitoring'] = {'Enabled': True}
    return raw_aws(service, operation, data, **kwargs)

lab.aws = aws

def user_data(start_app=True):
    swap = (HERE.parent / 'week1/swap.sh').read_text().replace('/umc/app/', PARAM_PREFIX)
    swap = swap.replace("IMAGE=$(p image)", "IMAGE=$(p image)\nPOOL=$(p db-pool-limit)")
    swap = swap.replace("} > /opt/umc/app.env", "  printf 'DB_POOL_LIMIT=%s\\nMETRICS_ENABLED=true\\n' \"$POOL\"\n} > /opt/umc/app.env")
    script = '''#!/bin/bash
set -euo pipefail
exec > >(tee /var/log/movielog-boot.log) 2>&1
dnf install -y docker amazon-cloudwatch-agent
systemctl enable --now docker
install -d -m 700 /opt/umc
'''
    script += "printf 'AWS_REGION=" + lab.REGION + "\\n' > /opt/umc/region.env\n"
    script += 'echo ' + base64.b64encode(swap.encode()).decode() + ' | base64 -d > /opt/umc/swap.sh\nchmod 700 /opt/umc/swap.sh\n'
    if start_app:
        config = (HERE / 'cloudwatch-agent.json').read_bytes()
        script += 'echo ' + base64.b64encode(config).decode() + ' | base64 -d > /opt/umc/cloudwatch.json\n'
        script += '/opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a fetch-config -m ec2 -s -c file:/opt/umc/cloudwatch.json\n'
        script += 'for attempt in $(seq 1 10); do if /opt/umc/swap.sh; then exit 0; fi; sleep 10; done\nexit 1\n'
    return base64.b64encode(script.encode()).decode()
lab.user_data = user_data

def foundation():
    if lab.state.get('cleanup_complete'):
        raise RuntimeError('Deleted state cannot be reused')
    if 'repo' not in lab.state:
        params = aws('ssm', 'describe-parameters', {'ParameterFilters': [
            {'Key': 'Name', 'Option': 'BeginsWith', 'Values': [PARAM_PREFIX]}]})['Parameters']
        if params:
            raise RuntimeError('Existing Infra3 parameters; refusing overwrite')
    lab.foundation()
    lab.parameter('db-pool-limit', '10')
    policy = {'Version': '2012-10-17', 'Statement': [
        {'Effect': 'Allow', 'Action': 'cloudwatch:PutMetricData', 'Resource': '*',
         'Condition': {'StringEquals': {'cloudwatch:namespace': 'CWAgent'}}},
        {'Effect': 'Allow', 'Action': ['ec2:DescribeTags', 'ec2:DescribeVolumes'], 'Resource': '*'}]}
    aws('iam', 'put-role-policy', {'RoleName': lab.state['role'], 'PolicyName': 'Infra3MemoryMetrics',
        'PolicyDocument': json.dumps(policy)})

def cleanup_start():
    if lab.state.get('loadgen'):
        aws('ec2', 'terminate-instances', {'InstanceIds': [lab.state['loadgen']]})
    for key in ('loadgen_sg', 'app_sg'):
        if lab.state.get(key) and lab.state.get('alb_sg'):
            try:
                raw_aws('ec2', 'revoke-security-group-ingress', {'GroupId': lab.state['alb_sg'], 'IpPermissions': [
                    {'IpProtocol': 'tcp', 'FromPort': 80, 'ToPort': 80,
                     'UserIdGroupPairs': [{'GroupId': lab.state[key]}]}]})
            except RuntimeError as e:
                if not any(x in str(e) for x in ['InvalidPermission.NotFound', 'InvalidGroup.NotFound']): raise
    lab.cleanup_start()

def cleanup_finish():
    lab.cleanup_finish()
    if not lab.state.get('cleanup_complete'): return
    def remove(service, operation, data):
        try: raw_aws(service, operation, data)
        except RuntimeError as e:
            if not any(x in str(e) for x in ['NoSuchEntity', 'InvalidGroup.NotFound']): raise
    name = lab.state.get('loadgen_role')
    if name:
        remove('iam', 'remove-role-from-instance-profile', {'InstanceProfileName':name, 'RoleName':name})
        remove('iam', 'delete-instance-profile', {'InstanceProfileName':name})
        remove('iam', 'detach-role-policy', {'RoleName':name, 'PolicyArn':'arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore'})
        remove('iam', 'delete-role', {'RoleName':name})
    if lab.state.get('loadgen_sg'):
        remove('ec2', 'delete-security-group', {'GroupId':lab.state['loadgen_sg']})

def cluster():
    db=aws('rds','describe-db-instances',{'DBInstanceIdentifier':lab.state['db_id']})['DBInstances'][0]
    if db['DBInstanceStatus']!='available':
        print('RDS is '+db['DBInstanceStatus']+'; no additional EC2 created.');return
    lab.state['db_host']=db['Endpoint']['Address'];lab.save()
    lab.parameter('db-host',lab.state['db_host'])
    lab.parameter('bootstrap',lab.state['master_password'],True)
    lab.cluster()

def init_db():
    g=aws('autoscaling','describe-auto-scaling-groups',{'AutoScalingGroupNames':[lab.state['asg']]})['AutoScalingGroups'][0]
    if not g['Instances']:raise RuntimeError('Wait for the approved app nodes')
    # Existing initialization operation targets one of the two ASG nodes.
    lab.state['baseline']=g['Instances'][0]['InstanceId'];lab.save()
    lab.init_db()
    lab.state.pop('baseline',None);lab.save()

def scaling(metric):
    if metric not in ('cpu', 'memory'):
        raise ValueError('Expected cpu or memory')
    spec = ({'PredefinedMetricSpecification': {'PredefinedMetricType': 'ASGAverageCPUUtilization'}, 'TargetValue': 60}
            if metric == 'cpu' else {'CustomizedMetricSpecification': {
                'Namespace': 'CWAgent', 'MetricName': 'mem_used_percent', 'Statistic': 'Average',
                'Dimensions': [{'Name': 'AutoScalingGroupName', 'Value': lab.state['asg']}]}, 'TargetValue': 70})
    result = aws('autoscaling', 'put-scaling-policy', {'AutoScalingGroupName': lab.state['asg'],
        'PolicyName': lab.PREFIX + '-' + metric, 'PolicyType': 'TargetTrackingScaling',
        'EstimatedInstanceWarmup': 120, 'TargetTrackingConfiguration': {**spec, 'DisableScaleIn': True}})
    (HERE / 'evidence' / ('policy-' + metric + '.json')).write_text(json.dumps(result, indent=2))

if __name__ == '__main__':
    command = sys.argv[1]
    if command == 'foundation': foundation()
    elif command in ('cpu-policy', 'memory-policy'): scaling(command.split('-')[0])
    else:
        actions = {'inspect': lab.inspect, 'status': lab.status, 'init-db': init_db, 'cluster': cluster,
                   'wait-cluster': lab.wait_cluster, 'push-image': lab.push_image,
                   'cleanup-start': cleanup_start, 'cleanup-finish': cleanup_finish}
        actions[command]()
