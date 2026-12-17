"""Require both no visible process and zero coarse AIC usage before a run.
This is only a sampling screen. It cannot preclude future interference."""
import os,sys,time,subprocess,csv,re
from pathlib import Path
physical=int(os.getenv('LAB_PHYSICAL','7'))
def view(raw,gpu):
    # The chip detail row immediately follows a physical device row.
    lines=raw.splitlines()
    for i,line in enumerate(lines[:-1]):
        if re.match(r'^\|\s*'+str(gpu)+r'\s+910B3\s*\|',line):
            r=line.split('|')
            u=lines[i+1].split('|')
            return (int(u[3].split()[0]),float(r[3].split()[0]),int(re.findall(r'(\d+)\s*/\s*\d+',u[3])[-1]),
                'No running processes found in NPU '+str(gpu)+' ' in raw)
    raise ValueError(gpu)
def sample():
    return subprocess.check_output(['npu-smi','info'],text=True,timeout=12)
def watch(tag,seconds,limit):
    t0=time.monotonic()
    since=None
    dst=Path('results/load')
    dst.mkdir(parents=True,exist_ok=True)
    with (dst/(tag+'.vacant')).open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['unix','device','usage','power','hbm_used','no_visible_process'])
        while time.monotonic()-t0<limit:
            raw=sample()
            now=time.monotonic()
            stamp=time.time()
            v=view(raw,physical)
            for gpu in [6,7]:
                if 'No running processes found in NPU '+str(gpu) in raw or gpu==physical:
                    w.writerow([stamp,gpu,*view(raw,gpu)])
            f.flush()
            if not v[3] or v[0]>0:
                if since is not None:print('busy',physical,int(now-t0),v,flush=True)
                since=None
            elif since is None:
                since=now
                print('idle',physical,int(now-t0),v,flush=True)
            elif now-since>=seconds:
                print('clear',physical,int(now-since),'seconds',flush=True)
                return 0
            time.sleep(3.1)
    return 40
if __name__=='__main__':sys.exit(watch(sys.argv[1],int(sys.argv[2]),int(sys.argv[3])))
