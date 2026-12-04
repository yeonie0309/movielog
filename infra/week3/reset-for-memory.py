#!/usr/bin/env python3
"""Remove CPU trigger and restore two healthy nodes before the memory trial."""
import sys,time
import experiment as exp
s=exp.lab.state
exp.stop_faults()
exp.aws('autoscaling','delete-policy',{'AutoScalingGroupName':s['asg'],'PolicyName':exp.lab.PREFIX+'-cpu'})
exp.aws('autoscaling','update-auto-scaling-group',{'AutoScalingGroupName':s['asg'],'MinSize':2,'DesiredCapacity':2,'MaxSize':3})
for _ in range(36):
 g=exp.group();targets=exp.aws('elbv2','describe-target-health',{'TargetGroupArn':s['tg']})['TargetHealthDescriptions']
 healthy=sum(t['TargetHealth']['State']=='healthy' for t in targets)
 if len(g['Instances'])==2 and healthy==2:
  exp.snapshot('memory-ready');print('Two healthy targets restored; CPU policy removed.',flush=True);break
 time.sleep(5)
else:raise TimeoutError('Two-node restoration did not complete')
