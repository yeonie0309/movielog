#!/usr/bin/env python3
import base64
import json
import sys
import cloud

g=cloud.aws('autoscaling','describe-auto-scaling-groups',{'AutoScalingGroupNames':[cloud.lab.state['asg']]})['AutoScalingGroups'][0]
id=g['Instances'][0]['InstanceId']
encoded=base64.b64encode((cloud.HERE/'verify.cjs').read_bytes()).decode()
command=cloud.lab.remote(id,['set -eu','echo '+encoded+' | base64 -d | docker exec -i app sh -c "cat > /tmp/infra3-verify.cjs"',
 'docker exec app node /tmp/infra3-verify.cjs'])
r=cloud.aws('ssm','get-command-invocation',{'CommandId':command,'InstanceId':id})
text=r['StandardOutputContent'];value=json.loads(text[text.index('{'):])
(cloud.HERE/'evidence'/('mysql-contract-'+sys.argv[1]+'.json')).write_text(json.dumps(value,indent=2)+'\n')
