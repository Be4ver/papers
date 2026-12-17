"""Rebuild derived tables and figures from archived measurements, offline.
Run in an extracted, writable copy. Does not compile device code or contact a server."""
from pathlib import Path
import os, sys, argparse,subprocess
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--no-plots',action='store_true')
    p.add_argument('--log',default='results/verification/rebuild.log')
    args=p.parse_args()
    root=Path(__file__).resolve().parents[1]
    os.chdir(root)
    if not (root/'prebuilt/SHA256SUMS').exists():raise ValueError('Full research archive required')
    log=Path(args.log)
    log.parent.mkdir(exist_ok=True,parents=True)
    # Repeat the two summaries to also pick up extension tables and exact-reference rechecks.
    modules=('pmu aggregate extras statistics_ext supplement aggregate extras postprocess '
             'angle_summary cancel_tables report_tables review_ext continuous_report square_review paper_numbers worst_words').split()
    if not args.no_plots:
        modules.extend('plots plots_ext plots_finish plots_more'.split())
    modules.append('validate')
    env=dict(os.environ,PYTHONUTF8='1',MPLBACKEND='Agg',PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
    env.pop('PYTHONOPTIMIZE',None)
    with log.open('w',encoding='utf8') as f:
        for item in modules:
            print(item,flush=True)
            print('\n====',item,flush=True,file=f)
            cmd=[sys.executable,'scripts/'+item+'.py']
            if item=='validate':cmd.append('data')
            z=subprocess.run(cmd,env=env,stdout=f,stderr=subprocess.STDOUT)
            if z.returncode:
                f.flush()
                print('\n'.join(log.read_text(encoding='utf8',errors='replace').splitlines()[-15:]))
                raise SystemExit(z.returncode)
        print('All stages completed.',file=f)
if __name__=='__main__':main()
