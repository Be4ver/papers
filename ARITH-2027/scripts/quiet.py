"""Read-only check for a consecutive idle period before a measurement sequence."""
import os,sys,time,subprocess
from pathlib import Path
physical=os.getenv('LAB_PHYSICAL','7')
t0=time.monotonic()
since=None
need=int(sys.argv[1]) if len(sys.argv)>1 else 45
limit=int(sys.argv[2]) if len(sys.argv)>2 else 1800
while time.monotonic()-t0<limit:
    state=subprocess.check_output(['npu-smi','info'],text=True,timeout=12)
    idle=('No running processes found in NPU '+physical+' ') in state
    now=time.monotonic()
    if not idle:
        if since is not None:print('busy, elapsed',int(now-t0),flush=True)
        since=None
    elif since is None:
        since=now
        print('no visible process',physical,'elapsed',int(now-t0),flush=True)
    elif now-since>=need:
        print('ready',physical,int(now-since),'seconds',flush=True)
        sys.exit(0)
    time.sleep(3)
sys.exit(40)
