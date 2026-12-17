"""Profile exactly the release binary with the ordered key in each recorded manifest."""
from pathlib import Path
from hashlib import sha256
import os,json,subprocess,sys
R=Path('results')
os.environ['MPG_LIB']=os.getenv('MPG_LIB',str(Path('tmp/build/libmpg.so').resolve()))
src=Path(os.environ['MPG_LIB'])
digest=lambda p:sha256(p.read_bytes()).hexdigest()
def run(mode,q,kernel,tag=None,shape='8192_8192_8192_1_0'):
    name='final_'+(tag or q)
    path=R/'formal'/f'{mode}_{shape}_p1.json'
    sample=json.loads(path.read_text())
    assert sample['libsha']==digest(src) and q in sample['configs']
    if isinstance(kernel,int):
        folder=list((R/'profiles').glob(name+'_*_*/PipeUtilization.csv'))
        if len(folder)==kernel:return
        args=['bash','scripts/multi.sh',str(path),q,str(kernel),name]
    else:
        folder=R/'profiles'/name
        if (folder/'PipeUtilization.csv').exists():
            a=(folder/'config.txt').read_text().splitlines()
            assert a[:3]==[str(path),q,kernel] and digest(path) in a[4] and sample['libsha'] in a[5]
            return
        args=['bash','scripts/prof.sh',str(path),q,kernel,name]
    print('PROFILE',args,flush=True)
    subprocess.run(args,check=True)
def main(part):
    if part=='core':
        for key in ['half_nd','half_pk','half_prepare','half_dev']:
            run('half',key,'ar_pack' if key=='half_prepare' else 'ar_cube')
        for key in ['fp','fp_nd','fp_asym','cast','rot','rot_QP128','L86']:
            run('device',key,'ar_cube')
        for key in ['fp_old','cast_old','rot_old','three_old']:run('device',key,'mpg_mat')
        for key in ['three','onlyA','onlyB']:run('device',key,'ar_ctrl')
        for key in ['rot','cast','three','w64','scaled','onlyA','onlyB']:
            run('phase',key+'_s2','ar_pack')
        run('device','rot_mix','ar_overlap')
    elif part=='combined':
        for key,n in [('w64',4),('scaled',4),('adaptive',6),('rot_guard',5),('rot_wave',6)]:run('device',key,n)
    elif part=='short':
        for k in [128,512,1024]:
            for key in ['rot','fp','cast']:
                run('device',key,'ar_cube',f'K{k}_{key}',f'8192_8192_{k}_1_0')
        for sh in range(3):
            s=f'128_128_512_320_{sh}'
            for key in ['rot','fp','cast','rot_old']:
                run('device',key,'mpg_mat' if key.endswith('_old') else 'ar_cube',f'b{sh}_{key}',s)
            run('phase','rot_s2','ar_pack',f'b{sh}_enc',s)
    else:raise KeyError(part)
if __name__=='__main__':
    for i in sys.argv[1:]: main(i)
