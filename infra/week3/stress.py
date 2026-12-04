#!/usr/bin/env python3
"""Bounded fault, synthetic lab only. systemd adds a second hard timeout/cgroup limit."""
import json
import multiprocessing
import sys
import time

DURATION=600

def cpu():
    end=time.monotonic()+DURATION
    while time.monotonic()<end:
        busy=time.monotonic()+0.08
        while time.monotonic()<busy:pass
        time.sleep(0.02)

def memory():
    blocks=[];end=time.monotonic()+DURATION
    while time.monotonic()<end:
        values={line.split(':')[0]:int(line.split()[1])*1024 for line in open('/proc/meminfo') if line.startswith(('MemTotal:','MemAvailable:'))}
        used=1-values['MemAvailable']/values['MemTotal']
        if used<0.80 and values['MemAvailable']>175*1024**2 and len(blocks)<60:
            blocks.append(bytearray(b'x'*(8*1024**2)))
        print(json.dumps({'at':time.time(),'usedBasedOnAvailable':used,'allocatedMiB':len(blocks)*8}),flush=True)
        time.sleep(2)

if __name__=='__main__':
    if sys.argv[1]=='cpu':
        children=[multiprocessing.Process(target=cpu) for _ in range(2)]
        for p in children:p.start()
        for p in children:p.join()
    elif sys.argv[1]=='memory':memory()
    else:raise ValueError('cpu|memory')
