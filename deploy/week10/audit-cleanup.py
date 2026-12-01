"""Read-only AWS confirmation, followed by disposal of this run's local secrets."""
import datetime
import json
import provision as p

def main():
    s=p.state
    instance=p.aws('ec2','describe-instances',InstanceIds=[s['instance_id']])['Reservations'][0]['Instances'][0]
    databases=p.aws('rds','describe-db-instances')['DBInstances']
    volumes=p.aws('ec2','describe-volumes',Filters=[{'Name':'tag:Project','Values':[p.NAME]}])['Volumes']
    snapshots=p.aws('rds','describe-db-snapshots',DBInstanceIdentifier=s['db_id'])['DBSnapshots']
    groups=p.aws('ec2','describe-security-groups',Filters=[{'Name':'tag:Project','Values':[p.NAME]}])['SecurityGroups']
    keys=p.aws('ec2','describe-key-pairs',Filters=[{'Name':'key-name','Values':[p.NAME]}])['KeyPairs']
    subnets=p.aws('rds','describe-db-subnet-groups')['DBSubnetGroups']
    result={'verifiedAtUtc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':p.NAME,
      'ec2State':instance['State']['Name'],
      'remainingRds':sum(d['DBInstanceIdentifier']==s['db_id'] for d in databases),
      'remainingEbsVolumes':len(volumes),'remainingRdsSnapshots':len(snapshots),
      'remainingSecurityGroups':len(groups),'remainingKeyPairs':len(keys),
      'remainingDbSubnetGroups':sum(d['DBSubnetGroupName']==s['db_subnet_group'] for d in subnets),
      'apiStatus':'verification complete; resources deleted; API URL no longer operational'}
    assert result['ec2State']=='terminated' and not any(v for k,v in result.items() if k.startswith('remaining'))
    (p.EVIDENCE/'cleanup-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    for key in ['master_password','app_password','jwt_secret']:s.pop(key,None)
    p.save()
    for name in ['ssh.pem','bootstrap.json','production.env','fixture.json','probe.json']:
        (p.PRIVATE/name).unlink(missing_ok=True)
    print('No remaining run resources; private credentials removed.')

if __name__=='__main__':main()
