"""Approved, isolated week-10 lab. Private state is never submission evidence."""
import json
import os
import re
from pathlib import Path
import secrets
import subprocess
import sys
import urllib.request

ROOT = Path(__file__).resolve().parent
RUN = os.environ.get('MOVIELOG_LAB_RUN', '')
if RUN and not re.fullmatch(r'[a-z][a-z0-9-]{0,32}', RUN):
    raise ValueError('Invalid lab run name')
PRIVATE = ROOT / '.local' / RUN if RUN else ROOT / '.local'
PRIVATE.mkdir(mode=0o700, exist_ok=True)
os.chmod(PRIVATE, 0o700)
STATE = PRIVATE / 'state.json'
state = json.loads(STATE.read_text()) if STATE.exists() else {}
PROFILE, REGION = 'umc-infra', 'ap-southeast-2'
NAME = 'movielog-pe10-' + RUN if RUN else 'movielog-pe10-20261201'
EVIDENCE = ROOT.parent.parent / 'evidence/week10-backend'
if RUN:
    EVIDENCE = EVIDENCE / RUN
EVIDENCE.mkdir(parents=True, exist_ok=True)

def save():
    STATE.touch(mode=0o600, exist_ok=True)
    os.chmod(STATE, 0o600)
    STATE.write_text(json.dumps(state, indent=2))

def aws(service, operation, **args):
    payload = PRIVATE / 'request.json'
    payload.touch(mode=0o600, exist_ok=True)
    payload.write_text(json.dumps(args))
    try:
        p = subprocess.run(['aws', service, operation, '--profile', PROFILE,
            '--region', REGION, '--cli-input-json', 'file://' + str(payload),
            '--output', 'json'], capture_output=True, text=True)
    finally:
        payload.unlink(missing_ok=True)
    if p.returncode:
        error_file = PRIVATE / 'last-error.txt'
        error_file.touch(mode=0o600, exist_ok=True)
        error_file.write_text(p.stderr)
        # Do not echo AWS request payloads or generated credentials.
        raise RuntimeError(service + '/' + operation + ' failed; inspect privately')
    return json.loads(p.stdout) if p.stdout.strip() else {}

def ensure(key, action):
    if key not in state:
        state[key] = action()
        save()
    return state[key]

def provision():
    if state.get('ec2_deletion_requested') or state.get('db_deletion_requested'):
        raise RuntimeError('This lab was deleted. Do not reuse its state; obtain fresh deployment approval.')
    account = aws('sts', 'get-caller-identity')['Account']
    if account != '189923011699':
        raise RuntimeError('Unexpected account; refusing provisioning')
    vpc = ensure('vpc', lambda: aws('ec2', 'describe-vpcs', Filters=[{'Name':'is-default','Values':['true']}])['Vpcs'][0]['VpcId'])
    subnets = aws('ec2', 'describe-subnets', Filters=[{'Name':'vpc-id','Values':[vpc]}])['Subnets']
    ensure('tester_cidr', lambda: urllib.request.urlopen('https://checkip.amazonaws.com', timeout=15).read().decode().strip() + '/32')
    tags = [{'Key':'Project','Value':NAME}, {'Key':'Purpose','Value':'UMC-week10-ephemeral'}]
    def group(suffix):
        return aws('ec2','create-security-group', GroupName=NAME+'-'+suffix,
            Description='Week 10 isolated '+suffix, VpcId=vpc,
            TagSpecifications=[{'ResourceType':'security-group','Tags':tags}])['GroupId']
    ec2sg = ensure('ec2_sg',lambda:group('app'))
    rdssg = ensure('rds_sg',lambda:group('db'))
    if not state.get('ingress'):
        aws('ec2','authorize-security-group-ingress', GroupId=ec2sg, IpPermissions=[
          {'IpProtocol':'tcp','FromPort':port,'ToPort':port,'IpRanges':[{'CidrIp':state['tester_cidr']}]} for port in [22,3000]])
        aws('ec2','authorize-security-group-ingress', GroupId=rdssg, IpPermissions=[
          {'IpProtocol':'tcp','FromPort':3306,'ToPort':3306,'UserIdGroupPairs':[{'GroupId':ec2sg}]}])
        state['ingress']=True; save()
    def keypair():
        result=aws('ec2','create-key-pair', KeyName=NAME, KeyType='ed25519')
        key=PRIVATE/'ssh.pem'; key.touch(mode=0o600); key.write_text(result['KeyMaterial'])
        return result['KeyPairId']
    ensure('key_id',keypair)
    ensure('master_password', lambda: secrets.token_urlsafe(24))
    ensure('app_password', lambda: secrets.token_urlsafe(32))
    ensure('jwt_secret', lambda: secrets.token_urlsafe(48))
    def dbsubnet():
        return aws('rds','create-db-subnet-group', DBSubnetGroupName=NAME,
          DBSubnetGroupDescription='Private week10 RDS', SubnetIds=[s['SubnetId'] for s in subnets], Tags=tags)['DBSubnetGroup']['DBSubnetGroupName']
    ensure('db_subnet_group', dbsubnet)
    def database():
        return aws('rds','create-db-instance', DBInstanceIdentifier=NAME, Engine='mysql', EngineVersion='8.4.7',
          DBInstanceClass='db.t4g.micro', AllocatedStorage=20, StorageType='gp3', StorageEncrypted=True,
          MasterUsername='lab_admin', MasterUserPassword=state['master_password'], DBName='movie_db',
          DBSubnetGroupName=state['db_subnet_group'], VpcSecurityGroupIds=[rdssg],
          PubliclyAccessible=False, MultiAZ=False, BackupRetentionPeriod=0, CopyTagsToSnapshot=True,
          DeletionProtection=False, AutoMinorVersionUpgrade=False, Tags=tags)['DBInstance']['DBInstanceIdentifier']
    ensure('db_id',database)
    def instance():
        ami=aws('ssm','get-parameter', Name='/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-arm64')['Parameter']['Value']
        return aws('ec2','run-instances',ImageId=ami,InstanceType='t4g.micro',MinCount=1,MaxCount=1,
          KeyName=NAME, MetadataOptions={'HttpTokens':'required'},
          NetworkInterfaces=[{'DeviceIndex':0,'SubnetId':subnets[0]['SubnetId'],'Groups':[ec2sg],'AssociatePublicIpAddress':True,'DeleteOnTermination':True}],
          BlockDeviceMappings=[{'DeviceName':'/dev/xvda','Ebs':{'VolumeSize':8,'VolumeType':'gp3','Encrypted':True,'DeleteOnTermination':True}}],
          CreditSpecification={'CpuCredits':'standard'},
          TagSpecifications=[{'ResourceType':r,'Tags':tags} for r in ['instance','volume']])['Instances'][0]['InstanceId']
    ensure('instance_id',instance)
    print('Dedicated EC2 and private RDS creation requested. Secrets saved only in ignored private state.')

if __name__=='__main__':
    if sys.argv[1:] != ['create-approved']:
        raise SystemExit('Explicit create-approved argument required; obtain user approval first.')
    provision()
