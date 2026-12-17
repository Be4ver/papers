from pathlib import Path
import csv,statistics,json,sys
def table(root,name):
    return list(csv.DictReader((root/(name+'.csv')).open()))
def nums(rows,col):
    return [float(r[col]) for r in rows if r.get(col,'NA') not in ('','NA',None,'N/A')]
def avg(rows,col):
    a=nums(rows,col)
    return statistics.mean(a) if a else 0.
def collect(p):
    t=table(p,'OpBasicInfo')[0]
    pp=table(p,'PipeUtilization')
    mm=table(p,'Memory')
    ca=table(p,'L2Cache')
    l0=table(p,'MemoryL0')
    cc=table(p,'ArithmeticUtilization')
    ac=nums(pp,'aic_time(us)')
    av=nums(pp,'aiv_time(us)')
    values=dict(label=p.name,kernel=t['Op Name'],task_us=float(t['Task Duration(us)']),cores=len(ac),lanes=len(av),
           freq=t['Current Freq'],min_core=min(ac or av),max_core=max(ac or av),
           balance=statistics.mean(ac or av)/max(ac or av))
    for k in ('aic_cube','aic_mte1','aic_mte2','aic_fixpipe','aic_scalar','aiv_vec','aiv_mte2','aiv_mte3','aiv_scalar'):
        values[k+'_us']=avg(pp,k+'_time(us)')
        values[k+'_pct']=100*avg(pp,k+'_ratio')
    for k in ('aic','aiv'):
        values[k+'_L2_hit']=avg(ca,k+'_read_hit_rate(%)')
    for pth in ('GM_to_L1','L0C_to_GM','GM_to_UB','UB_to_GM'):
        values[pth+'_GiB']=sum(nums(mm,pth+'_datas(KB)'))/2**20
        values[pth+'_bw_use']=avg(mm,pth+'_bw_usage_rate(%)')
    # These counters include L2-serviced requests. They do not establish HBM traffic.
    for k in ('read_main_memory','write_main_memory'):
        values[k+'_GiB']=sum(nums(mm,k+'_datas(KB)'))/2**20
    for k in ('l0a','l0b'):
        values[k+'_per_core_write_GBs']=avg(l0,'aic_'+k+'_write_bw(GB/s)')
    for k in ('aic_mte1_instructions','aic_mte2_instructions'):
        values[k]=sum(nums(mm,k))
    for k in ('aic_cube_fops','aic_cube_total_instr_number'):
        values[k]=sum(nums(cc,k))
    return values
if __name__=='__main__':
    paths=[p.parent for p in sorted(Path('results/profiles').glob('*/OpBasicInfo.csv')) if (p.parent/'PipeUtilization.csv').exists()]
    vals=[collect(p) for p in paths]
    with open('results/profile_summary.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=vals[0])
        w.writeheader()
        w.writerows(vals)
    print('label us Cube% MTE1% MTE2% FIX% Scalar% L2hit% L1GiB loadbal%')
    for r in vals:
        print(r['label'],*[round(r[k],2) for k in ('task_us','aic_cube_pct','aic_mte1_pct','aic_mte2_pct','aic_fixpipe_pct','aic_scalar_pct','aic_L2_hit','GM_to_L1_GiB')],round(100*r['balance'],2))
