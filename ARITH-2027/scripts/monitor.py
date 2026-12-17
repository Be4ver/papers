"""Record read-only npu-smi state for this command; never change clocks."""
import subprocess,sys,re,os,csv,time,threading
from pathlib import Path
dst=Path('results/load')
dst.mkdir(parents=True,exist_ok=True)
tag=sys.argv[1]
physical=os.environ.get('LAB_PHYSICAL','7')
def get(kind):
    return subprocess.check_output(['npu-smi','info','-t',kind,'-i',physical],text=True,timeout=12)
def pick(raw,label):
    s=re.search(re.escape(label)+r'\s*:\s*([.\d]+)',raw)
    return s.group(1) if s else ''
def info():
    return subprocess.check_output(['npu-smi','info'],text=True,timeout=12)
stop=threading.Event()
def watch():
    with (dst/(tag+'.csv')).open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['unix','pid','physical','mhz','core_pct','hbm_used_pct','temp_c','power_w','cube_pct','vec_pct','hbm_bw_pct'])
        while not stop.is_set():
            try:
                now=time.time()
                r=get('common')
                u=get('usages')
                w.writerow([now,child.pid,physical,*[pick(r,k) for k in ('Aicore curFreq(MHZ)','Aicore Usage Rate(%)','HBM Usage Rate(%)','Temperature(C)','NPU Real-time Power(W)')],*[pick(u,k) for k in ('Aicube Usage Rate(%)','Aivector Usage Rate(%)','HBM Bandwidth Usage Rate(%)')]])
                f.flush()
            except Exception as exc:
                print('monitor',repr(exc),file=sys.stderr,flush=True)
            stop.wait(1.4)
snap=info()
(dst/(tag+'.start')).write_text(snap)
if 'No running processes found in NPU '+physical not in snap:
    print('Device health snapshot requires review: '+physical,file=sys.stderr)
    sys.exit(40)
child=subprocess.Popen(sys.argv[2:])
th=threading.Thread(target=watch)
th.start()
rc=child.wait()
stop.set()
th.join()
(dst/(tag+'.end')).write_text(info())
sys.exit(rc)
