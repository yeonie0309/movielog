"""Delete only this lab's resources after evidence capture and user authorization."""
import sys
import provision as p

def cleanup():
    s=p.state
    if s.get('instance_id') and not s.get('ec2_deletion_requested'):
        p.aws('ec2','terminate-instances',InstanceIds=[s['instance_id']])
        s['ec2_deletion_requested']=True;p.save()
    if s.get('db_id') and not s.get('db_deletion_requested'):
        p.aws('rds','delete-db-instance',DBInstanceIdentifier=s['db_id'],SkipFinalSnapshot=True,DeleteAutomatedBackups=True)
        s['db_deletion_requested']=True;p.save()
    databases=p.aws('rds','describe-db-instances')['DBInstances']
    instance=p.aws('ec2','describe-instances',InstanceIds=[s['instance_id']])['Reservations'][0]['Instances'][0]
    if any(db['DBInstanceIdentifier']==s['db_id'] for db in databases) or instance['State']['Name']!='terminated':
        print('Deletion requested; wait for EC2/RDS deletion before removing their network groups.');return
    # Remove the DB group first because its inbound rule references the EC2 group.
    for key in ['rds_sg','ec2_sg']:
        if s.get(key) and not s.get(key+'_deleted'):
            p.aws('ec2','delete-security-group',GroupId=s[key]);s[key+'_deleted']=True;p.save()
    if not s.get('subnet_group_deleted'):
        p.aws('rds','delete-db-subnet-group',DBSubnetGroupName=s['db_subnet_group']);s['subnet_group_deleted']=True;p.save()
    if not s.get('key_deleted'):
        p.aws('ec2','delete-key-pair',KeyName=p.NAME);s['key_deleted']=True;p.save()
    print('Dedicated EC2, RDS, disks, security groups, subnet group and AWS key pair deleted.')

if __name__=='__main__':
    if sys.argv[1:]!=['delete-approved']:raise SystemExit('Explicit delete-approved argument required after evidence capture.')
    cleanup()
