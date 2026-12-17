"""Figures for the independent controls. Keep trials separated by protocol."""
from plots import *
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
navy='#173655';orange='#c6492b';teal='#057c77';blue='#216899';gold='#ab701b';purple='#7f498c';gray='#53697c'
def sethead(f,t,cap,cols=1):
    f.suptitle(t,fontsize=14,weight='bold',color=navy,ha='left',x=.014,y=1.14 if cols==1 else 1.13)
    f.text(.014,1.035,cap,fontsize=9.5,ha='left',va='bottom',color=gray)
def pairs():
    v=r('pair_times')
    f,ax=plt.subplots(1,2,figsize=(9.05,3.8),sharey=True)
    for j,title in enumerate(['Shared A','Shared B']):
        a=ax[j]
        sub=v[v.share==j+1]
        for tag,colour,label,mark,ls in [('fp_tuned',navy,'FP32 tuned','o','-'),('rot_tuned',blue,'Split','s',':'),
                                         ('rot_pair',purple,'Paired outputs','^','--'),('rot_local',orange,'Local ring','o','-'),
                                         ('rot_prepared',teal,'Prepared','D','-.')]:
            z=sub[sub.name==tag].sort_values('k')
            a.plot(z.k,z.median_us,marker=mark,c=colour,ls=ls,label=label,ms=5)
            a.fill_between(z.k,z.p10_us,z.p90_us,color=colour,alpha=.06,linewidth=0)
        a.set_title(title,pad=8);a.set_xticks([128,256,384,512]);a.set_xlabel('Reduction length K')
        a.set_ylim(0,1.04*v[v.name.isin(['rot_tuned','rot_pair','rot_local'])].p90_us.max())
    ax[0].set_ylabel('Batch time (µs)')
    ax[1].legend(ncol=1,loc='upper left',fontsize=8)
    sethead(f,'Sharing one factor across 320 independent 128 × 128 outputs',
            'Three processes with 41 calls each. Lines show medians, shaded bands show P10–P90. All dual paths use rot128.')
    put(f,'21_shared')
def queue():
    t=r('queued_summary')
    t=t[(t['size']==41)&(t.unit.isin(['individual','window']))&(t['mode']!='markers')]
    designs=[('half_nd','Half ND',teal),('half_pk','Half packed',blue),('fp','FP32',navy),
             ('rot_s1','Prepared dual',gold),('rot','Full dual',orange)]
    f,ax=plt.subplots(figsize=(9,3.9))
    x=np.arange(4);tick=[512,4096,8192,128]
    for j,(key,label,clr) in enumerate(designs):
        v=t[t.name==key].pivot(index='m',columns='unit',values='median_us').loc[tick]
        ratio=v.window/v.individual
        px=x+.154*(j-2)
        ax.bar(px,100*(ratio-1),bottom=100,width=.143,label=label,color=clr)
        for h,w in zip(px,ratio):
            ax.text(h,w*100+(-2 if w<1 else 2),f'{w*100:.0f}',color=clr,
                    weight='bold',fontsize=8.3,ha='center',va='top' if w<1 else 'bottom')
    ax.axhline(100,c=navy,lw=.8);ax.set_xticks(x,['512³','4096² × 128','8192³','320 × 128² × 512'])
    ax.set_ylim(30,127);ax.set_yticks([40,60,80,100,120])
    ax.set_ylabel('Queued / synchronized time (%)')
    ax.legend(ncol=5,loc='upper center',fontsize=8.7,handlelength=1.3)
    sethead(f,'How much does one synchronization per call cost?',
         'Median time per call from a 41-call event window divided by the single-call median. Below 100% favors queuing.')
    put(f,'22_queue')
def loads():
    t=r('load_laws_summary').query('site=="primary" and reference=="full"')
    laws=['normal','signed','chol','half','narrow','sparse','mag-6','cancel']
    f,ax=plt.subplots(1,2,figsize=(9.4,4.1),sharey=True,width_ratios=[1.16,1])
    y=np.arange(len(laws))
    for i,(key,tag,col,marker) in enumerate([('fp','FP32',navy,'s'),('rot','rot128',orange,'o'),('three','Three',teal,'^')]):
        z=t[t.name==key].set_index('kind').loc[laws]
        yy=y+(i-1)*.21
        ax[0].plot([z.p10_us.to_numpy()/1000,z.p90_us.to_numpy()/1000],[yy,yy],c=col,lw=1.7)
        ax[0].scatter(z.median_us/1000,yy,c=col,s=27,marker=marker,label=tag)
        ax[1].scatter(z.rf,yy,c=col,s=27,marker=marker)
    ax[0].set_yticks(y,['Normal','Signed U','Positive U','FP16 grid','Near 1','Sparse','Scale 10⁻⁶','Cancellation'])
    ax[0].invert_yaxis();ax[0].set_xlabel('Device latency (ms)');ax[0].set_xlim(7.4,18)
    ax[1].set_xlabel('Relative Frobenius error on sampled output')
    ax[1].set_xscale('log');ax[1].set_xlim(1e-9,1.05);ax[1].set_xticks([1e-9,1e-7,1e-5,1e-3,1e-1])
    ax[0].legend(loc='lower center',bbox_to_anchor=(.5,1.01),ncol=3,fontsize=8.5,borderaxespad=0)
    ax[1].set_title('256 × 256 output sample',fontsize=10,pad=8)
    for a in ax:a.grid(axis='x',visible=True)
    sethead(f,'Input-dependent timing and numerical risk at 8192³',
         'Three fresh seeds per law. Bars span P10–P90 of device calls. Accuracy estimates use all 8192 reduction entries.',2)
    put(f,'23_load_laws')
def wide():
    t=r('wide_winners')
    keys=['normal','signed','pos','chol','log6','laplace','half','narrow','mag-4','cancel']
    names=['Normal','Signed U','Positive U','U(0.1, 1.1)','Log range 10⁶','Laplace','FP16 grid','Near 1','Scale 10⁻⁴','Cancellation']
    v=t.pivot(index='kind',columns='k',values='name').loc[keys]
    z=t.pivot(index='kind',columns='k',values='lam').loc[keys]
    f,a=plt.subplots(figsize=(8.8,4.5))
    cm=mc.ListedColormap(['#e0ecf1','#b8dadc','#93c6c3','#f8d79c','#e7a584'])
    a.imshow(z,cmap=cm,norm=mc.BoundaryNorm([0,70,88,100,200,300],5),aspect='auto')
    for (y,x),val in np.ndenumerate(v.to_numpy()):
        a.text(x,y,{'a512':'a512','a256':'a256','rot':'rot128'}.get(val,val.lstrip('L')),ha='center',va='center',fontsize=9.2,c=navy)
    a.set_yticks(range(10),names);a.set_xticks(range(10),v.columns);a.set_xlabel('Logical reduction length K')
    a.grid(False);a.set_xticks(np.arange(-.5,10,1),minor=True);a.set_yticks(np.arange(-.5,10,1),minor=True)
    a.grid(which='minor',axis='both',color='white',lw=1.8)
    a.tick_params(which='both',length=0)
    sethead(f,'Which coefficient wins each of the 100 matrix tests?',
        'Minimum three-seed median error on 128² outputs. Numbers are λ. Labels a256 and a512 use a = 1 − 1/d with d = 256 and 512.')
    put(f,'24_angles')
def merge():
    v=r('tail_times').query("condition=='device'")
    f,axes=plt.subplots(1,3,figsize=(9.5,3.7),sharey=True)
    for a,n in zip(axes,[1024,4096,8192]):
        z=v[v.n==n].set_index('name')
        for y,(k,l) in enumerate([('w64','Weighted dual'),('scaled','Scaled three'),('adaptive','Guarded three')]):
            b=z.loc[k+'_match','median_us']
            q=z.loc[k+'_tail','median_us']
            c=teal if q<b else orange
            val=100*(q/b-1)
            a.barh(y,val,color=c,height=.52)
            a.text(val+(.72 if val>0 else -.72),y,f'{val:+.1f}%',ha='left' if val>0 else 'right',va='center',c=c,weight='bold',fontsize=9)
        a.set_title(str(n)+'³',pad=7);a.set_xlim(-15,31)
        a.set_xticks([-10,0,10,20])
        a.axvline(0,c=navy,lw=.8);a.grid(False);a.grid(axis='x',visible=True)
        a.set_yticks([0,1,2],['Weighted dual','Scaled three','Guarded three'])
        a.set_xlabel('Change in latency (%)')
    axes[0].invert_yaxis()
    sethead(f,'Streaming the weighted merge helps at larger sizes',
        'Full device path versus the same tile plan with separate merging. Negative values indicate less time. Three seeds.')
    put(f,'25_merge')
def direct():
    v=r('profile_summary')
    f,axes=plt.subplots(1,2,figsize=(9.05,3.7))
    for a,key,head in zip(axes,['half','rot'],['Prepared half inputs','Prepared rot128 inputs']):
        t=v.set_index('label').loc[['final_p18_'+key+'_'+j for j in ['030','011','022','033']]]
        y=np.arange(4,dtype=float)
        a.set_title(head,pad=9);a.set_xlim(0,108);a.set_xticks([0,25,50,75,100]);a.set_xlabel('Active share of core time (%)')
        a.set_yticks(y,['Via L1','A direct','B direct','Both direct']);a.invert_yaxis()
        a.grid(False);a.grid(axis='x',visible=True)
        for j,(k,tag,c) in enumerate([('cube','Cube',orange),('mte1','MTE1',teal),('mte2','MTE2',navy)]):
            a.barh(y+(j-1)*.222,t['aic_'+k+'_pct'],color=c,height=.2,label=tag)
        a.set_ylim(3.52,-.96);a.legend(ncol=3,loc='upper left',fontsize=8.2)
    sethead(f,'Direct loads into L0 reduce overlap on this schedule',
        'Individual msprof op replays at 8192³. Activities can overlap. A shorter MTE1 interval need not reduce latency.')
    put(f,'26_direct')
if __name__=='__main__':
    for fn in [pairs,queue,loads,wide,merge,direct]:fn()
