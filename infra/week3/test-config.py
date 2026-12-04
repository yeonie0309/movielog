"""Offline checks: inspect generated requests and bootstrap without AWS calls."""
import base64
import json
import unittest
import cloud

class LabConfig(unittest.TestCase):
    def test_isolation(self):
        self.assertEqual(cloud.lab.PREFIX, 'movielog-infra3')
        self.assertEqual(cloud.lab.STATE_FILE, cloud.LOCAL / 'state.json')
        self.assertEqual(cloud.PARAM_PREFIX, '/umc/infra3/')

    def test_asg_bootstrap_health_and_credit_mode(self):
        self.assertIn("'HealthCheckType': 'EC2', 'DefaultInstanceWarmup': 120", cloud.source)
        self.assertIn("'MaxSize': 3", cloud.source)
        self.assertIn("'CpuCredits': 'unlimited'", cloud.source)

    def test_no_separate_initializer(self):
        with self.assertRaisesRegex(RuntimeError, 'not authorized'):
            cloud.aws('ec2','run-instances',{'ClientToken':'movielog-infra3-baseline'})

    def test_bootstrap(self):
        script = base64.b64decode(cloud.user_data()).decode()
        self.assertIn('amazon-cloudwatch-agent-ctl', script)
        self.assertNotIn('/umc/app/', script)
        encoded = script.split('echo ', 1)[1].split(' | base64', 1)[0]
        swap = base64.b64decode(encoded).decode()
        self.assertIn('POOL=$(p db-pool-limit)', swap)
        self.assertIn('DB_POOL_LIMIT=%s', swap)
        self.assertIn('/umc/infra3/', swap)
        self.assertNotIn('DB_PASSWORD=', script)

    def test_memory_dimensions(self):
        config = json.loads((cloud.HERE / 'cloudwatch-agent.json').read_text())
        self.assertEqual(config['metrics']['aggregation_dimensions'], [['AutoScalingGroupName']])
        self.assertEqual(config['metrics']['metrics_collected']['mem']['measurement'], ['mem_used_percent'])

    def test_no_direct_app_ingress(self):
        calls=[]
        original=cloud.raw_aws
        cloud.raw_aws=lambda *a, **kw: calls.append(a) or {}
        try:
            cloud.aws('ec2', 'authorize-security-group-ingress', {'IpPermissions':[
                {'FromPort':3000, 'IpRanges':[{'CidrIp':'0.0.0.0/0'}]}]})
            self.assertEqual(calls, [])
            cloud.aws('elbv2', 'create-load-balancer', {'Scheme':'internet-facing'})
            self.assertEqual(calls[0][2]['Scheme'], 'internal')
        finally:
            cloud.raw_aws=original

if __name__ == '__main__': unittest.main()
