"""Markdown companion tables generated from measurements. No NPU required."""
from pathlib import Path
import pandas as pd
import numpy as np
R=Path('results')
def get(name):return pd.read_csv(R/(name+'.csv'))
def fmt(x,d=3):
    if pd.isna(x):return '—'
    if not np.isfinite(x):return '∞'
    return ('{:.%df}'%d).format(x)
def sci(x):return '—' if pd.isna(x) else ('∞' if not np.isfinite(x) else '%.3g'%x)
def md(path,title,spec):
    text=['# '+title,'','[返回研究报告](research_report.md)','']
    for head,note,names,rows in spec:
        if not rows:continue
        text.extend(['## '+head,'',note,'','|'+'|'.join(names)+'|','|'+'|'.join(['---']+['---:']*(len(names)-1))+'|'])
        for row in rows:
            assert len(row)==len(names),(row,names)
            text.append('|'+'|'.join(map(str,row))+'|')
        text.append('')
    Path('report',path+'.md').write_text('\n'.join(text),encoding='utf-8')
def main():
    f=get('performance')
    v=get('speedup')
    shape=['m','n','k','batch','share'];key=shape+['condition','name']
    assert f.processes.eq(3).all()
    a=f.set_index(key);w=v.set_index(key)
    outputs=[]
    for sq in [True,False]:
        sample=f[(f.batch==1)&(f.condition=='device')&(f.name=='rot')&(f.m.eq(f.k)==sq)].sort_values(['m','k'])
        h=[];g=[];r=[];rates=[]
        for row in sample.itertuples():
            stem=(row.m,row.n,row.k,1,0)
            def conf(q,mode='device'):return a.loc[stem+(mode,q)]
            def time(q,mode='device'):return fmt(conf(q,mode).median_us/1000,4)
            def speed(q,mode='device'):return w.loc[stem+(mode,q)]
            s=speed('rot')
            tag=str(row.m) if sq else '×'.join(map(str,stem[:3]))
            h.append([tag,s.baseline,fmt(s.baseline_us/1000,4),time('cast'),time('rot_s2','phase'),time('rot_s1','phase'),
                      time('rot'),time('three'),time('scaled'),time('adaptive')])
            r.append([tag,*[fmt(x) for x in (s.vs_old,s.vs_self,s.vs_vendor,s.vs_best,s.process_low,s.process_high,speed('cast').vs_best,
                       speed('three').vs_best,speed('rot_s1','phase').vs_best,speed('rot','host').vs_best)],fmt(100*s.saving_vs_three,2)])
            g.append([tag,*[time(q,'half') for q in ['half_nd','half_pk','half_prepare','half_dev','half_vendor']],
                        *[fmt(conf(q,'half').effective_TF,2) for q in ['half_nd','half_pk','half_dev']],
                        time('half_nd','half_host'),time('half_dev','half_host')])
            rates.append([tag,*[fmt(conf(q).effective_TF,2) for q in [s.baseline,'cast','rot','three']],
                    fmt(conf('rot').cube_TF,2),fmt(100*conf('rot').peak_fraction,2),fmt(conf('three').cube_TF,2),
                    fmt(100*conf(s.baseline).peak_fraction,2),fmt(speed('rot','host').baseline_us/1000,3),time('rot','host')])
        label='方阵' if sq else '固定输出、改变 K'
        outputs.extend([
           (label+'的延迟','单位 ms。全部为 3 进程中位数，单独阶段不相加。shape 是方阵阶数或 M×N×K。原生 FP32 输入。',['shape','基线名','最快 FP32','单项','编码','预编码双乘','完整双乘','三项','缩放三项','保护三项'],h),
           (label+'的加速比','前六个数为含编码 rot128 相对于各 FP32 或按进程重新选基线的范围。单项、三项各自含编码。预编码只与本组 fp_s1 比。主机含拷贝。末列为 100(1−rot/three)。',['shape','旧自研','新自研最快','厂商','有效最快','进程最小','进程最大','单项','三项','预编码','主机','节时 %'],r),
           (label+'的原生半精度输入','前五项 ms。厂商项是被审查的 aclnnMm 路径，资格见厂商检查。三个 TF 列为 TFLOP/s。末两项为主机全程 ms。',['shape','ND','已打包','仅重排','含重排','厂商','ND TF','已打包 TF','完整 TF','ND 主机','完整主机'],g),
           (label+'的吞吐与主机延迟','前四项为有效 TFLOP/s，执行量计入所有矩阵乘项。峰值比按名义 1.8 GHz。末两项单位 ms。',['shape','FP32','单项','双乘','三项','双乘执行','峰值 %','三项执行','FP32 峰值 %','主机 FP32','主机 rot'],rates)])
    t=f[(f.m==8192)&(f.k==8192)&(f.n==8192)]
    rows=[[q.condition,q.name,q.count,*[fmt(x/1000,4) for x in (q.min_us,q.median_us,q.mean_us,q.p10_us,q.p90_us,q.sd_us)],
           fmt(q.effective_TF,2),fmt(q.cube_TF,2)] for q in t.itertuples()]
    outputs.append(('8192 阶所有正式时间分组','时间均为毫秒，sd 用样本标准差。预热不在数量中。厂商半精度时间只作路径诊断，表中保留原始值。',['条件','名称','次数','Min','Median','Mean','P10','P90','sd','有效 TF','执行 TF'],rows))
    md('performance_tables','性能附表',outputs)
    full=get('paper_full')
    out=[]
    for ref,tag in [('full','原始 FP32 参考'),('half','舍入输入参考')]:
        x=full[full.reference==ref]
        out.append((tag,'首个计时种子全部输出。误差指标定义见正文。末三列分别为三档逐元素容差的超差个数。',
                    ['实现','相对 F','放大率','最大绝对','最大相对','P99','P99.9','分量','非有限','宽','中','严'],
                    [[q.name,*map(sci,[q.rf,q.amplification,q.max_abs,q.max_rel,q.p99,q.p999,q.component]),q.nonfinite,
                         q.fail3_count,q.fail4_count,q.fail5_count] for q in x.itertuples()]))
    ss=get('stress_summary')
    xs=ss.pivot(index='kind',columns='name',values='median_rf')
    ratios=ss.pivot(index='kind',columns='name',values='median_factor')
    terms=['fp','cast','onlyA','onlyB','w64','rot','L86','three','scaled','adaptive']
    for name,arr in [('输入分布和相对 Frobenius 误差',xs),('相对 FP32 的误差放大倍数',ratios)]:
        out.append((name,'256 阶、三种子逐项中位数。∞ 为失败，— 为无可比较值。零基线且零误差按 0 处理。',['分布']+terms,
                    [[k,*[sci(row[q]) for q in terms]] for k,row in arr.iterrows()]))
    d=get('curve')
    for shape in [True,False]:
        rows=[]
        for (m,n,k),x in d[(d.m==d.k)==shape].groupby(['m','n','k']):
            z=x.groupby('name').rf.median()
            rows.append([m if shape else f'{m}×{n}×{k}',x.coverage.iloc[0],x.seed.nunique(),*[sci(z.get(q,np.nan)) for q in ['fp','fp_vendor','cast','half_input_ref','rot','rot_old','L86','three','scaled']]])
        out.append(('方阵阶数' if shape else '非方形乘法','三种子中位数，sample 表示抽取行和列、K 不缩短。单项半精度输入参考单列。',['形状','范围','种子','FP32','厂商','单项','单项半参考','双乘','双乘旧序','L86','三项','缩放三项'],rows))
    md('accuracy_tables','精度附表',out)
if __name__=='__main__':main()
