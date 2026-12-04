#!/usr/bin/env python3
"""Observe actual alarms/ASG/HTTP traffic; stop bounded faults on observed abort."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import experiment as exp
import loadgen
mode=sys.argv[1]
if mode not in ('cpu','memory'):raise ValueError('cpu|memory')
exp.cloud.scaling(mode)
loadgen.start(30,600,mode)
start=time.monotonic()
if mode=='memory':time.sleep(15)  # Capture an unstressed low-rate baseline before injection.
exp.faults(mode)
stopped=False
try:
 for n in range(24):
  exp.snapshot(f'{mode}-{n:02d}')
  targets=exp.aws('elbv2','describe-target-health',{'TargetGroupArn':exp.lab.state['tg']})['TargetHealthDescriptions']
  healthy=sum(t['TargetHealth']['State']=='healthy' for t in targets)
  command=exp.aws('ssm','send-command',{'InstanceIds':[exp.lab.state['loadgen']],'DocumentName':'AWS-RunShellScript','Parameters':{'commands':[
   f"test ! -f /opt/infra3/results/{mode}-30-abort || echo ABORT",
   f"test ! -f /opt/infra3/results/{mode}-30-progress.json || cat /opt/infra3/results/{mode}-30-progress.json",
   f"test ! -f /opt/infra3/results/{mode}-30.json || echo FINISHED"]}})['Command']['CommandId']
  # A bounded, non-blocking workflow; the parent receives progress from the session.
  time.sleep(4)
  inv=exp.aws('ssm','get-command-invocation',{'CommandId':command,'InstanceId':exp.lab.state['loadgen']})
  text=inv.get('StandardOutputContent','')
  print('PROBE',text,flush=True)
  if healthy==0 or 'ABORT' in text:
   exp.stop_faults();stopped=True;raise RuntimeError('Observed safety abort; record as failed experiment')
  if healthy==3 and not stopped:
   exp.stop_faults();stopped=True
   print('Three healthy targets observed; controlled fault stopped.',flush=True)
  if 'FINISHED' in text:break
  if time.monotonic()-start>750:raise TimeoutError('Scaling observation deadline')
  time.sleep(20)
 loadgen.collect(30,mode)
 exp.metrics(mode)
 exp.snapshot(mode+'-end')
finally:
 if not stopped:exp.stop_faults()
