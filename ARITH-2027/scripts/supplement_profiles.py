"""Each invocation uses the saved config and binary SHA for that exact campaign."""
from pathlib import Path
from hashlib import sha256
import os,sys,json,subprocess
R=Path('results')
def digest(p):return sha256(Path(p).read_bytes()).hexdigest()
def run(version,stem,entry,op,tag=None):
    p=R/version/(stem+'.json')
    lib=Path('tmp')/version/'libmpg.so'
    manifest=json.loads(p.read_bytes())
    assert digest(lib)==manifest['libsha'] and entry in manifest['configs']
    label='final_'+version+'_'+(tag or entry)
    out=R/'profiles'/label
    if not (out/'PipeUtilization.csv').exists():
        print('PROFILE',label,flush=True)
        subprocess.run(['bash','scripts/prof.sh',str(p),entry,op,label],check=True,env=dict(os.environ,MPG_LIB=str(lib.resolve())))
    fields=(out/'config.txt').read_text().splitlines()
    assert fields[:3]==[str(p),entry,op] and digest(p) in fields[4] and digest(lib) in fields[5]
def main(v):
    if v=='p3':
        for q in ['nd','nd_new','pre','pre_new']:
            run(v,'native_load_1',q,'ar_cube')
        for q in ['fp_new','pure_new','a64_new']:
            run(v,'mixed_load_1',q,'ar_cube')
    if v=='p4':
        for q in ['strict','strict4','three','Qall','Pall','Qall_enc']:
            run(v,'load_1',q,'ar_pack' if q.endswith('_enc') else 'ar_ctrl' if q.startswith(('strict','three')) else 'ar_cube')
    if v=='p5':
        for i in range(3):
            label='formal_128_128_512_320_'+str(i)+'_1'
            for q in ['rot_fused','cast_fused','rot_tuned','fp_tuned','rot_encode']:
                run(v,label,q,'ar_batch' if q.endswith('_fused') else 'ar_pack' if q.endswith('_encode') else 'ar_cube','b'+str(i)+'_'+q)
    if v=='p7':
        for i in range(3):
            label='formal_128_128_512_320_'+str(i)+'_1'
            for q in ['rot_local','cast_local','rot_fused','fp_tuned','rot_split']:
                run(v,label,q,'ar_local' if q.endswith('_local') else 'ar_batch' if q.endswith('_fused') else 'ar_cube','b'+str(i)+'_'+q)
    if v=='p8':
        for i in range(3):
            label='formal_128_128_512_320_'+str(i)+'_1'
            for q in (['rot_panel','cast_panel'] if not i else [])+['rot_cache','fp_cache','rot_local']:
                run(v,label,q,'ar_panel' if q.endswith('_panel') else 'ar_cube' if q=='fp_cache' else 'ar_local','b'+str(i)+'_'+q)
        for q in ['half_nd','half_pk','nd_new','nz_new']:
            run(v,'square_native_1',q,'ar_cube')
        for q in ['fp','fp_new','cast_new','rot','rot_new']:
            run(v,'square_load_1',q,'ar_cube')
    if v=='p6':
        for q in ['D64','D64_encoder','D64s8_encoder','D853_encoder','rot_encoder']:
            run(v,'load_1',q,'ar_pack' if q.endswith('_encoder') else 'ar_cube')
if __name__=='__main__':
    for version in sys.argv[1:]:main(version)
