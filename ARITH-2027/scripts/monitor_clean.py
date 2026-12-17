"""Same read-only device monitor, plus periodic PID sets for single-process trials.
No modification to other jobs. A contaminated run must be kept separate and repeated."""
from pathlib import Path
x=Path('scripts/monitor.py').read_text()
x=x.replace("def watch():","""extra=[]
def watch():""")
x=x.replace("now=time.time()",r"""now=time.time()
                active=sorted(set(map(int,re.findall(r'^\|\s*'+re.escape(physical)+r'\s+\d+\s*\|\s*(\d+)\s*\|',info(),flags=re.MULTILINE))))
                with (dst/(tag+'.pids')).open('a') as rec:
                    rec.write(str(now)+','+str(child.pid)+','+' '.join(map(str,active))+'\n')
                if set(active)-{child.pid}:extra.append(active)""")
x=x.replace("sys.exit(rc)", """if not rc and (extra or 'No running processes found in NPU '+physical not in (dst/(tag+'.end')).read_text()):
    print('Unexpected process, check timing group:',extra,flush=True)
    rc=41
sys.exit(rc)""")
exec(compile(x,'scripts/monitor.py','exec'))
