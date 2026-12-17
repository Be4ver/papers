"""Build every plot from archived data. Run aggregate.py and extras.py first."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import ticker as mt, colors as mc
from matplotlib.patches import Rectangle,FancyArrowPatch
R=Path('results');OUT=Path('figures')
OUT.mkdir(exist_ok=True)
def r(name):return pd.read_csv(R/(name+'.csv'))
def theme():
    plt.rcParams.update({'figure.facecolor':'white','axes.facecolor':'white','font.family':'DejaVu Sans',
       'font.size':10,'axes.titlesize':12,'axes.labelsize':10,'legend.fontsize':9,'xtick.labelsize':9,'ytick.labelsize':9,
       'axes.titleweight':'bold','axes.titlelocation':'left','axes.labelcolor':'#203449','axes.edgecolor':'#b1bcc7',
       'text.color':'#15293a','xtick.color':'#384e5f','ytick.color':'#384e5f','axes.spines.top':False,'axes.spines.right':False,
       'axes.axisbelow':True,'lines.linewidth':1.9,'axes.grid':True,'grid.color':'#dce4ea','grid.linewidth':.65,
       'axes.grid.axis':'y','legend.frameon':False,'pdf.fonttype':42,'ps.fonttype':42,'savefig.facecolor':'white',
       'figure.constrained_layout.use':True,'figure.constrained_layout.w_pad':.08,'figure.constrained_layout.h_pad':.07})
theme()
styles={
    'fp':('Native FP32','#24384e','o','-'),'cast':('Single FP16','#0072b2','s','--'),
    'rot':('rot128','#d14929','o','-'),'three':('Three terms','#00917c','^','-.'),
    'onlyA':('A only','#816bb1','d','-'),'onlyB':('B only','#755197','v','-.'),
    'scaled':('Scaled three','#52853d','D','--'),'adaptive':('Guarded three','#1b775b','v',':'),
    'w64':('W64','#b37c0c','P','--'),'L86':('λ = 86','#bb478f','X',':'),
    'rot_guard':('Guarded rot128','#944e31','p',':')}
def series(ax,x,y,key,label=None,**kw):
    lab,c,m,ls=styles[key]
    return ax.plot(x,y,color=c,marker=m,ms=4.6,ls=ls,label=label or lab,**kw)[0]
def put(f,name,paper=False):
    folder=Path('paper') if paper else OUT
    f.savefig(folder/(name+'.png'),dpi=350,bbox_inches='tight',pad_inches=.035 if paper else .08)
    f.savefig(folder/(name+'.pdf'),bbox_inches='tight',pad_inches=.035 if paper else .08,
               metadata={'Creator':'Matplotlib','CreationDate':None,'ModDate':None})
    plt.close(f);print(name,flush=True)
def square(x,small=False):
    x.set_xscale('log',base=2)
    ticks=np.array([512,1024,2048,3072,4096,6144,8192,12288,16384])
    if small:ticks=np.array([512,1024,2048,4096,8192,16384])
    ticks=ticks[ticks<=maxn]
    x.set_xticks(ticks)
    x.set_xticklabels([str(n) if n<1024 else f'{n//1024}k' for n in ticks],rotation=0)
    x.xaxis.set_minor_locator(mt.NullLocator())
    x.set_xlabel('Square order  (1k = 1024)')
def legend(ax,ncol=3):
    ax.legend(loc='upper left',ncol=ncol,bbox_to_anchor=(0,1.013),borderaxespad=.35,handlelength=2.5,columnspacing=1.45)
def title(a,t):a.set_title(t,pad=11)
def note(a,t):a.text(0,-.235,t,fontsize=8.5,color='#526476',transform=a.transAxes,ha='left',va='top')
p=r('performance');s=r('speedup');c=r('curve');a=r('anchor')
dev=p[(p.m==p.k)&(p.batch==1)&(p.condition=='device')].copy()
speed=s[(s.m==s.k)&(s.batch==1)&(s.condition=='device')]
best=dev[dev.alg.isin([-1,0])].sort_values('median_us').drop_duplicates('m').sort_values('m')
maxn=best.m.max()
kmain=['fp','cast','rot','three','scaled']
def squares():
    sizes=sorted(dev.m.unique())
    for i,col,ylab,ttl in [(1,'median_us','Device latency (ms)','End-to-end device latency by matrix order'),
             (2,'vs_best','Speedup over fastest measured FP32','Speedup including conversion and layout'),
             (3,'effective_TF','Effective throughput (TFLOP/s)','Useful product throughput')]:
        f,ax=plt.subplots(figsize=(7.35,4.45))
        for q in kmain:
            if i==2 and q=='fp':continue
            source=speed if i==2 else dev
            t=best if q=='fp' else source[source.name==q].sort_values('m')
            x=t.m.to_numpy()
            series(ax,x,t[col]/(1000 if i==1 else 1),q,label='Best FP32' if q=='fp' else None)
            if i==1:ax.fill_between(x,t.p10_us/1000,t.p90_us/1000,color=styles[q][1],alpha=.13,lw=0)
        square(ax);ax.set_ylabel(ylab);title(ax,ttl)
        if i==1:
            ax.set_yscale('log');ax.set_ylim(top=ax.get_ylim()[1]*4.8)
            note(ax,'Bands show P10–P90. All operands start in device memory as FP32. No deliberate pauses.')
        if i==2:
            ax.axhline(1,c=styles['fp'][1],lw=1,ls=':')
            ax.set_ylim(0,ax.get_ylim()[1]*1.18)
            note(ax,'The FP32 baseline is selected separately at each size. A ratio below one is a slowdown.')
        if i==3:
            ax.set_ylim(0,ax.get_ylim()[1]*1.20)
            note(ax,'All curves use 2MNK / time. Executed product counts differ by method.')
        legend(ax,3 if i!=2 else 4)
        put(f,{1:'01_latency',2:'02_speedup',3:'03_throughput'}[i])
    f,ax=plt.subplots(figsize=(7.35,4.4))
    for q in kmain:
        t=c[(c.m==c.k)&(c.name==q)&(c.m.isin(sizes))].groupby('m').rf.median()
        series(ax,t.index,t,q)
        ax.scatter([8192],[a[a.method==q].original_rf.iloc[0]],marker='o',s=65,facecolors='none',edgecolors=styles[q][1],linewidths=1.5)
    square(ax);ax.set_yscale('log');ax.set_ylim(3e-8,.003)
    ax.set_ylabel('Relative Frobenius error');title(ax,'Accuracy against binary64 products')
    note(ax,'Three-seed medians. Full through 2048, then 256 × 256 sampled entries. Rings mark the full 8192 trial.')
    legend(ax,3);put(f,'04_norm')
def heat(ax,values,names,cols,lo=-8,hi=0,fontsize=8):
    y=np.array(values,float)
    z=np.log10(np.maximum(y,10.**lo))
    col=plt.get_cmap('viridis').copy();col.set_bad('#4b142d')
    im=ax.imshow(np.ma.masked_invalid(z),cmap=col,vmin=lo,vmax=hi,aspect='auto')
    ax.set_xticks(range(len(cols)),cols);ax.set_yticks(range(len(names)),names)
    ax.grid(False)
    for i in range(len(y)):
        for j in range(len(cols)):
            v=y[i,j]
            text='NF' if not np.isfinite(v) else ('0' if v==0 else f'{v:.1e}'.replace('e-0','e-').replace('e+00',''))
            ax.text(j,i,text,ha='center',va='center',color='#0d2330' if np.isfinite(v) and z[i,j]>(lo+.51*(hi-lo)) else 'white',fontsize=fontsize)
    for sp in ax.spines.values():sp.set_visible(False)
    return im
def distributions():
    st=r('stress_summary')
    names={'normal':'Normal','chol':'U(0.1, 1.1)','signed':'U(−1, 1)','log10':'Log range 10¹⁰',
       'half':'FP16-exact','narrow':'1 + 0.001 N','svd6':'Condition 10⁶','rank8':'Rank 8','spd':'SPD','cancel':'Cancellation',
       'mag-6':'Scale 10⁻⁶','big':'Scale 10⁵','ties':'Midpoint ties'}
    alg=['fp','cast','onlyA','rot','w64','three','scaled','adaptive']
    t=st.pivot(index='kind',columns='name',values='median_rf').loc[list(names),alg]
    f,ax=plt.subplots(figsize=(8.3,5.35))
    heat(ax,t.values,list(names.values()),['FP32','Single','A only','rot128','W64','Three','Scaled','Guarded'],fontsize=8)
    title(ax,'Relative Frobenius error across input families')
    ax.text(0,-.10,'256 × 256 × 256  ·  Three-seed median  ·  NF = nonfinite output  ·  Color runs from 10⁻⁸ to 1 on a log scale.',
            fontsize=8.4,transform=ax.transAxes)
    put(f,'05_distributions')
def coefficients():
    t=r('theory/integer_lambda')
    lam=t.method.str.slice(1).astype(int).to_numpy()
    u=2**-11
    exact=(lam-1)*u*u+(2*u+u*u)*(1+(lam-1)*u)**2/lam
    j=t.worst_relative.idxmin()
    b=r('coefficients').query("k==4096")
    f,axes=plt.subplots(1,2,figsize=(8.35,3.78))
    ax=axes[0]
    ax.plot(lam,exact*1e6,ls='--',color='#435168',label='Ideal bound')
    ax.plot(lam,1e6*t.worst_relative,color='#d14929',label='FP32 grid')
    ax.axvline(63.9453349,color='#435168',lw=1,alpha=.65,ls=':')
    ax.scatter(lam[j],t.worst_relative[j]*1e6,color='#d14929',s=34,zorder=4)
    ax.annotate('90',xy=(90,27.65),xytext=(124,24),arrowprops=dict(arrowstyle='->',color='#486474'),fontsize=9)
    ax.text(60,54,'63.95',ha='right',fontsize=9)
    ax.set_ylim(20,71);ax.set_xlabel('λ');ax.set_ylabel('Worst relative error (ppm)');title(ax,'Scalar product on [1, 2]')
    ax.legend(loc='upper right')
    ax=axes[1]
    for law,lab,co,lin in [('normal','Normal','#d14929','-'),('signed','Signed uniform','#0072b2','--'),('chol','Positive uniform','#00917c','-.')]:
        v=b[b.distribution==law].sort_values('lam')
        y=v.rf/v.rf.min()
        ax.plot(v.lam,y,label=lab,ls=lin,c=co)
        ax.scatter(v.loc[y.idxmin(),'lam'],1.,color=co,zorder=4,s=27)
    ax.set_ylim(.989,1.25);ax.set_ylabel('Error / best tested error');ax.set_xlabel('λ');title(ax,'NPU products at K = 4096')
    ax.legend(loc='upper right')
    put(f,'06_coefficients')
def shortk():
    f,axes=plt.subplots(1,2,figsize=(8.45,3.82))
    for n,lin in [(4096,'-'),(8192,'--')]:
        for q in ['rot','cast','three']:
            y=s[(s.m==n)&(s.k<n)&(s.batch==1)&(s.condition=='device')&(s.name==q)].sort_values('k')
            label=styles[q][0]+(' 4k' if n==4096 else ' 8k')
            axes[0].plot(y.k,y.vs_best,color=styles[q][1],marker='o' if n==4096 else 's',ls=lin,label=label,ms=4)
            z=c[(c.m==n)&(c.k<n)&(c.name==q)].groupby('k').rf.median()
            axes[1].plot(z.index,z,color=styles[q][1],marker='o' if n==4096 else 's',ls=lin,ms=4)
        z=c[(c.m==n)&(c.k<n)&(c.name=='fp')].groupby('k').rf.median()
        axes[1].plot(z.index,z,color=styles['fp'][1],marker='o' if n==4096 else 's',ls=lin,ms=4)
    for ax in axes:
        ax.set_xscale('log',base=2);ax.set_xticks([128,512,1024,2048],['128','512','1024','2048']);ax.set_xlabel('K')
    axes[0].set_ylabel('Speedup over best FP32');axes[0].set_ylim(.6,4.3);axes[0].axhline(1,c='#354c63',ls=':',lw=1)
    axes[0].legend(loc='upper left',ncol=2,fontsize=8)
    axes[1].set_yscale('log');axes[1].set_ylabel('Sampled relative Frobenius error')
    axes[1].annotate('FP32',xy=(1100,2.8e-7),xytext=(570,1e-6),arrowprops=dict(arrowstyle='->',color='#435168'))
    title(axes[0],'Resident inputs');title(axes[1],'Full reduction length')
    put(f,'07_reduction_length')
def phases():
    f,ax=plt.subplots(figsize=(7.4,4.22))
    t=p[(p.m==8192)&(p.k==8192)]
    def q(mode,key):return t[(t.name==key)&(t.condition==mode)].median_us.iloc[0]/1000
    rows=[('Native FP16',*[q('half',i) for i in ('half_prepare','half_pk','half_dev')])]
    for key in ('cast','rot','w64','three','scaled','adaptive'):
        rows.append((styles[key][0],q('phase',key+'_s2'),q('phase',key+'_s1'),q('device',key)))
    xx=np.arange(len(rows))
    for i,(label,col) in enumerate([('Encode or pack','#93b6cd'),('Prepared inputs','#2e6286'),('Full device','#d14929')]):
        ax.bar(xx+(i-1)*.257,[t[i+1] for t in rows],.235,label=label,color=col)
    ax.set_xticks(xx,[t[0] for t in rows],rotation=15,ha='right')
    ax.set_ylabel('Median latency (ms)');ax.set_ylim(0,20)
    title(ax,'Independent phase measurements at 8192');legend(ax)
    note(ax,'Prepared times include any required final merge. Independent medians are not additive.')
    put(f,'08_phases')
def reuse():
    if not (R/'reuse.csv').exists():return
    w=r('reuse');sizes=sorted(w.m.unique())
    f,axes=plt.subplots(1,len(sizes),figsize=(3.1*len(sizes)+.8,3.3),squeeze=False,sharey=True)
    for ax,n in zip(axes[0],sizes):
        for j,(label,col) in enumerate([('Fixed A','#0b6dae'),('Fixed B','#ba4e21'),('Fixed A and B','#048770')],1):
            z=w[(w.m==n)&(w.name=='rot_reuse')&(w.fixed==j)].sort_values('repeat')
            ax.plot(z["repeat"],z.vs_best,marker=['o','s','^'][j-1],label=label,c=col,ms=4,ls=['-','--','-.'][j-1])
        ax.set_xscale('log',base=2);ax.set_xticks([1,4,16,64,128],['1','4','16','64','128']);ax.set_xlabel('Uses per sequence')
        ax.axhline(1,c='#3a4c5e',ls=':',lw=1);title(ax,f'Order {n}')
    axes[0][0].set_ylabel('Speedup over best FP32');axes[0][0].legend(loc='best')
    put(f,'09_reuse')
def pareto():
    f,ax=plt.subplots(figsize=(7.35,4.5))
    z=a[a.method.isin(styles)&(a.condition=='device')].sort_values('median_us')
    top=np.inf;front=[]
    txt={'fp':(6,3),'cast':(8,8),'onlyA':(4,7),'onlyB':(-28,-16),'scaled':(-50,-13),'adaptive':(5,12),
         'rot':(-40,14),'L86':(-30,-21),'rot_guard':(8,-16),'w64':(14,12),'three':(4,5)}
    for _,x in z.iterrows():
        t=x.median_us/1000;y=x.original_rf
        if y<top:top=y;front.append((t,y))
        name=x.method;label,col,m,_=styles[name]
        ax.scatter(t,y,s=55,c=col,marker=m,edgecolors='white',lw=.45,zorder=4)
        ax.annotate(label,xy=(t,y),xytext=txt[name],textcoords='offset points',fontsize=8.4,arrowprops=dict(arrowstyle='-',color='#8394a1',lw=.75))
    ax.plot(*zip(*front),lw=1.3,c='#728394',ls='--',zorder=2)
    ax.set_xlim(4.7,19.7);ax.set_yscale('log');ax.set_ylim(1.50e-7,8e-4)
    ax.set_xlabel('Device median (ms)');ax.set_ylabel('Relative Frobenius error')
    title(ax,'Time and error at 8192 with normal inputs')
    note(ax,'Dashed segments join nondominated observations. Small differences can be below timing variability.')
    put(f,'10_pareto')
def activity():
    v=r('profile_summary').set_index('label')
    keys=['cast_old','half_nd','half_pk','rot_old','rot','rot_mix','fp_old','fp','three']
    names=['Single V1','Half ND','Half NZ','rot V1','rot128','Fused rot','FP32 V1','FP32','Three']
    f,ax=plt.subplots(figsize=(8.3,4.35))
    xx=np.arange(len(keys))
    for i,(q,label,col) in enumerate([('cube','Cube','#d14929'),('mte1','MTE1','#609bc1'),('mte2','MTE2','#24507b'),
        ('fixpipe','Fixpipe','#93b8af'),('scalar','Scalar','#367970')]):
        vals=[v.at['final_'+k,'aic_'+q+'_pct'] for k in keys]
        ax.bar(xx+(i-2)*.165,vals,width=.15,label=label,color=col)
    ax.set_xticks(xx,names,rotation=17,ha='right');ax.set_ylim(0,119);ax.set_yticks(range(0,101,20));ax.set_ylabel('Mean active fraction (%)')
    title(ax,'Matrix pipelines during matched profiler replays');legend(ax,5)
    note(ax,'Per-core activity ratios overlap. The 8192 replays measure individual tasks at 1.8 GHz.')
    put(f,'11_pipelines')
def ranges():
    v=r('range')
    v['exponent']=v.kind.str[3:].astype(int)
    f,axes=plt.subplots(2,1,figsize=(7.4,4.5))
    for ax,q in zip(axes,['rot','rot_guard']):
        z=v[v.name==q].pivot_table(index='m',columns='exponent',values='rf',aggfunc='median')
        heat(ax,z.values,list(map(str,z.index)),[str(j) for j in z.columns],fontsize=8.5)
        ax.set_ylabel('Order');title(ax,styles[q][0])
    ax.set_xlabel('Exponent e of the input scale 10ᵉ  ·  Median relative error  ·  NF = nonfinite')
    put(f,'12_range')
if __name__=='__main__':
    for func in [squares,distributions,coefficients,shortk,phases,reuse,pareto,activity,ranges]:func()
