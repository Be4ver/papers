"""Rebuild the offline, Chinese result browser. Only combine measured rows with matching provenance."""
import pandas as pd,numpy as np,sys,hashlib,json,math
from pathlib import Path
from collections import Counter
root=Path(__file__).resolve().parents[1]
R=root/'results'
def r(k):return pd.read_csv(R/(k+'.csv'),float_precision='round_trip')
def f(k):return json.loads((R/(k+'.json')).read_bytes())
def scalar(x):return float(x) if x is not None and np.isfinite(x) else None
fps=['fp','fp_asym','fp_nd','fp_old','fp_vendor']
def record(name,t=None,score=None):
    stat=[None]*5 if t is None else [float(t[k]) for k in ['median_us','p10_us','p90_us','sd_us','mean_us']]
    if score is None:err=[None,None,None,None]
    else:
        assert len(score)==3 and score.seed.nunique()==3
        err=[scalar(score.rf.median()),scalar(score.rf.max()),int(score['nonfinite'].sum()),scalar(score.fail4.max())]
    return [name,*stat,*err]
def add(group,law,label,size,rows,source,cov,notes=''):
    assert len({row[0] for row in rows})==len(rows) and len(rows)>0
    if group not in ('压力测试','原生 FP16'):assert any(k[0]=='rot' for k in rows)
    G.append(dict(group=group,law=law,label=label,n=size,data=rows,source=source,coverage=cov,note=notes))
G=[]
t=r('performance');full=r('all_full_reference')
curve=r('curve');batch=r('batch');raw=r('stress')
seeds=[3102401,3102417,3102429]
for cond in ['device','gap','host','half']:
    grp=t[t.condition==cond]
    for dims,df in grp.groupby(['m','n','k','batch','share']):
        m,n,k,b,s=map(int,dims);shape=f'{m}_{n}_{k}_{b}_{s}'
        y=curve if b==1 else batch[batch.share==s]
        q=y[(y.m==m)&(y.n==n)&(y.k==k)]
        assert len(q)>0
        ref='half' if cond=='half' else 'full'
        label=f'{m} × {n} × {k}'
        if b>1:label+=f' · {b} 批 · '+['独立','共享 A','共享 B'][s]
        rows=[]
        for i,seed in enumerate(seeds,1):
            u=f(f'formal/{cond}_{shape}_p{i}')
            assert u['seed']==seed
            pairs=q[q.seed==seed][['source_sha_a','source_sha_b']].drop_duplicates().values.tolist()
            assert len(pairs)==1 and pairs[0]==u['sources']
        cov='全量' if (m,n,k)==(8192,)*3 or q.coverage.eq('full').all() else '抽样 256 × 256，K 完整'
        origin='performance.csv · '+('all_full_reference.csv' if (m,n,k)==(8192,)*3 else ('curve.csv' if b==1 else 'batch.csv'))
        for _,p in df.iterrows():
            name=p['name']
            if p.scope not in [0,3,1] or name=='half_vendor':continue
            if (m,n,k)==(8192,)*3:
                scores=full[(full.name==name)&(full.reference==ref)]
            elif b>1:
                scores=q[(q.name==name)&(q.reference==ref)]
            else:
                task='half_input_ref' if ref=='half' else name
                scores=q[q.name==task]
                if ref=='half':
                    # A CAST reference alone cannot establish identical output with a new native schedule.
                    scores=None
                elif len(scores)>0:
                    config=json.loads(p.plan);config['scope']=0
                    if any(json.loads(x)!=config for x in scores.plan):scores=None
            if scores is not None and len(scores)==0:scores=None
            rows.append(record(name,p,scores))
        if cond=='half':
            add('原生 FP16','设备端',label,[m,n,k,b,s],rows,origin,cov,
                '参考为先舍入到 FP16 后的输入。仅列保留 FP32 输出精度的自研入口，ND、已打包与含打包的输入状态不同。')
        else:
            add('主试验',{'device':'完整设备','host':'含主机传输','gap':'间隔 16 ms'}[cond],label,[m,n,k,b,s],rows,origin,cov,
                '原生 FP32 标准正态。准确度取相同输入与对应设备计划。'+('间隔在事件之外。' if cond=='gap' else ''))
times=r('continuous_summary')
x=times[times.rep==0];rows=[]
for _,p in x.iterrows():
    nm=p['name']
    if nm.startswith('half') or nm.endswith('_s1'):continue
    rows.append(record(nm,p,full[(full.name==nm)&(full.reference=='full')]))
add('主试验','连续 492 次','8192 × 8192 × 8192',[8192]*3+[1,0],rows,'continuous_summary.csv · all_full_reference.csv','全量',
    '每项九个窗口，共 4428 次。计时后用相同输入核对所有计划的哈希。')
tt=r('target_methods')
ac=r('target_accuracy')
name_map={'cancel':'消去 A','cancel2':'消去 B','chol':'U(0.1, 1.1)','half':'FP16 可表示','narrow':'窄分布','mag-6':'尺度 10⁻⁶','mag5':'尺度 10⁵','normal':'标准正态','signed':'U(−1, 1)'}
for (kind,k),d in tt.groupby(['kind','k']):
    rows=[]
    for _,v in d.iterrows():
        cut=ac[(ac.kind==kind)&(ac.k==k)&(ac.name==v['name'])]
        row=record(v['name'],v,cut)
        assert row[7]==scalar(v.worst_rf) and row[8]==v.nonfinite
        rows.append(row)
    add('等精度对照',name_map[kind],f'1024 × 1024 × {k}',[1024,1024,int(k),1,0],rows,
        'target_methods.csv · target_accuracy.csv','全量','每种方法均需三个独立种子达到目标。可与 target_decisions.csv 的 abs_rf 行核对。')
st=r('square_statistics')
sa=r('square_accuracy').query('reference=="scores"')
for (kind,n),d in st[st.scope=='device'].groupby(['law','n']):
    rows=[]
    for _,v in d.iterrows():
        cut=sa[(sa.law==kind)&(sa.n==n)&(sa.name==v['name'])]
        rows.append(record(v['name'],v,cut))
    add('未调优尺寸',{'iid':'独立随机','plus':'同号配对','minus':'反号配对'}[kind],f'{n} × {n} × {n}',[int(n)]*3+[1,0],
        rows,'square_statistics.csv · square_accuracy.csv','全量' if n<=1280 else '抽样 256 × 256，K 完整',
        f'借用 {int(v.training_n)} 阶配置。配对组只改变 B 后半行的符号，输入幅值完全相同。')
for kind,d in raw.groupby('kind'):
    rows=[]
    for name,v in d.groupby('name'):
        if name=='half_input_ref':continue
        rows.append(record(name,None,v))
    add('压力测试',name_map.get(kind,kind),'256 × 256 × 256',[256,256,256,1,0],rows,
        'stress.csv','全量','只展示精度。该组没有与每次输入相配的速度测量。')
doc=(root/'notes/atlas.html.tpl').read_text(encoding='utf8')
json_text=json.dumps(G,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<',r'\u003c')
assert doc.count('/*DATA*/')==1
(root/'report/explore.html').write_bytes(doc.replace('/*DATA*/',json_text).encode('utf8'))
print(Counter(t['group'] for t in G), 'records',sum(len(g['data']) for g in G))
