"""Strict idle checks before/after a single trial or a profile suite.
Process sampling is available for single-process runs. Background activity
can be invisible to PID lists, so record usage and skip non-idle boards."""
from quiet_core import sample,view,watch,physical
from pathlib import Path
import time,sys,subprocess
if __name__=='__main__':
    tag=sys.argv[1]
    if watch(tag,6,1800):sys.exit(40)
    profile=sys.argv[2]=='--profile'
    mode='monitor' if profile else 'monitor_clean'
    command=[sys.executable,'scripts/'+mode+'.py',tag,*sys.argv[2+int(profile):]]
    rc=subprocess.call(command)
    if rc:sys.exit(rc)
    t=[]
    for _ in range(3):
        time.sleep(1.2)
        t.append(view(sample(),physical))
    with Path('results/load',tag+'.after').open('w') as f:
        print(t,file=f)
    if any(v[0]!=0 or not v[3] for v in t):
        print('Activity in the subsequent sample window',t,flush=True)
        sys.exit(42)
