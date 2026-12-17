"""Schematic is a layout. Every other panel reads archived trials."""
from plots import *
from matplotlib.patches import FancyBboxPatch
styles.update({'D64':('D64','#1665ac','s','--'),'D853':('D85⅓','#008b7e','^','-'),
               'D79':('D79','#804786','d','-.'),'D64s8':('D64, s = 8','#675197','*',':')})
navy='#173655';orange='#c6492b';teal='#057c77';blue='#216899'
def schematic():
    f,ax=plt.subplots(figsize=(9.4,5.72),layout='constrained')
    ax.axis('off');ax.set_xlim(0,100);ax.set_ylim(0,62);ax.grid(False)
    def txt(x,y,s,size=9,c=navy,w='normal',ha='center'):
        ax.text(x,y,s,color=c,weight=w,fontsize=size,ha=ha,va='center')
    def box(x,y,w,h,line,cap,fc='#e6f0f6',c=navy):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.16,rounding_size=1.0',ec='none',fc=fc))
        txt(x+w/2,y+h*.66,line,10,c,'bold')
        txt(x+w/2,y+h*.31,cap,8.4,c)
    def arrow(x,y,x2,y2,c=navy):
        ax.add_patch(FancyArrowPatch((x,y),(x2,y2),arrowstyle='-|>',color=c,mutation_scale=12,lw=1.25))
    txt(0,60,'rot128   /   8192-square streaming kernel',14,navy,'bold',ha='left')
    txt(0,56.4,'40 vector cores encode disjoint tiles into blocks for direct matrix loads.',10,ha='left')
    box(.1,44,19.8,9.5,'FP32 in GM','A and B, row major')
    box(23.3,44,22.1,9.5,'AIV  /  UB','4096 elements per slice','#e5f6f2',teal)
    box(48.8,44,26,9.5,'Packed GM  /  NZ','Q then P, 64 values each','#e5f6f2',teal)
    box(78.1,44,21.6,9.5,'MTE2  /  L1','4 slots of 96 KiB')
    for x,y in [(20,23.2),(45.5,48.7),(74.9,78.1)]:arrow(x,48.75,y,48.75)
    arrow(89,44,89,38.6)
    txt(0,40.8,'20 matrix cores own disjoint 256 × 128 outputs. The effective reduction length is 2K.',10,ha='left')
    box(.1,28.3,19.8,9.7,'FP32 in GM','One store per result')
    box(23.3,28.3,22.1,9.7,'Fixpipe','Wait for final product')
    box(48.8,28.3,26,9.7,'MMAD  /  L0C','128 KiB, FP32 sum','#fcece3',orange)
    box(78.1,28.3,21.6,9.7,'MTE1  /  L0A,B','Two slots per operand')
    for x,y in [(23.2,20),(48.7,45.5),(78,74.9)]:arrow(x,33,y,33)
    ax.axhline(25.5,c='#bed2e1',lw=1)
    txt(.4,22.7,'Physical reduction group',10,navy,'bold',ha='left')
    txt(52,22.7,'Data dependencies for one output tile',10,navy,'bold',ha='left')
    def cell(x,y,w,h,text,c,sz=9):
        ax.add_patch(Rectangle((x,y),w,h,fc=c,ec='white',lw=1))
        txt(x+w/2,y+h/2,text,sz,'white','bold')
    for j,clr in enumerate([teal,orange]):
        cell(1+9*j,8.2,9,11.4,[r'$Q_A$',r'$P_A$'][j],clr)
        cell(24.5,8.2+5.7*(1-j),9.5,5.7,[r'$Q_B$',r'$P_B$'][j],clr)
    txt(21.8,14,'×',13)
    txt(36.4,14,'→',12)
    cell(39,8.2,10.2,11.4,'C',navy,10)
    for x,cap in [(10,'256 × 128'),(29.2,'128 × 128'),(44.1,'256 × 128')]:txt(x,6.15,cap,8.2)
    for j,label in enumerate(['L1 fill','L0 fill','Cube','Store']):
        y=18.1-j*3.7
        txt(52,y,label,8.2,ha='left')
        ax.plot([60,99],[y,y],c='#e3edf2',lw=1,zorder=0)
    for j,t in enumerate([0,1]):
        cell(60+11*j,16.7,4.8,2.85,'G'+str(t),blue,7.6)
        for k in [0,1]:
            x=65+11*j+5.5*k
            col=[teal,orange][k]
            cell(x,13,4.8,2.85,['Q','P'][k]+str(j),col,7.5)
            cell(x+5.1,9.3,5.35,2.85,['Q','P'][k]+str(j),col,7.5)
    txt(92,10.6,'…',10);cell(93.9,5.6,5.1,2.85,'C',navy,7.5)
    txt(0,1.7,'A and B occupy 64 and 32 KiB per L1 slot. One inner step uses 32 and 16 KiB in L0. The timeline is schematic.',8.8,ha='left')
    put(f,'13_layout')
def batch_local():
    t=r('p7_timings')
    f,axes=plt.subplots(1,3,figsize=(9.2,3.65),sharey=True)
    for sh,ax in enumerate(axes):
        q=t[t.share==sh]
        for j,(key,lab,col,m,ls) in enumerate([('rot_tuned','Split',navy,'o',':'),('rot_fused','Global gates',blue,'s','--'),
                                 ('rot_local','Per-core ring',orange,'o','-'),('rot_prepared','Prepared',teal,'^','-.')]):
            z=q[q.name==key].sort_values('k')
            ax.plot(z.k,z.vs_best,color=col,marker=m,lw=1.75,ms=4,ls=ls,label=lab)
        ax.set_xlabel('K');ax.set_xticks([128,256,384,512]);ax.set_ylim(.1,2.03)
        ax.axhline(1,lw=1,color='#718696');title(ax,['Independent','Shared A','Shared B'][sh])
    axes[0].set_ylabel('Speedup over best FP32 in P7');axes[0].legend(loc='upper left',ncol=2,fontsize=7.6,columnspacing=1.,handlelength=2.0)
    f.supxlabel('320 products per launch. Prepared excludes encoding. All other curves include it.',fontsize=8.6,color='#526476')
    put(f,'14_batch')
def rates():
    t=r('load_points')
    z=t[(t.m==8192)&(t.k==8192)&(t.core_pct>0)]
    f,ax=plt.subplots(1,2,figsize=(8.3,3.65))
    for j,(key,unit) in enumerate([('mhz','Core clock (MHz)'),('power_w','Power (W)')]):
        for i,(mode,col) in enumerate(zip(['device','steady','gap','host'],[orange,navy,teal,blue])):
            y=z[z.condition==mode][key].dropna().to_numpy()
            spread=np.linspace(-.25,.25,len(y))
            x=i+spread
            ax[j].scatter(x,y,c=col,s=16,alpha=.64,lw=0)
            ax[j].plot([i-.31,i+.31],[np.median(y)]*2,c=col,lw=2.25)
        ax[j].set_xticks([0,1,2,3],['No pause','41 calls','16 ms gap','Host'])
        title(ax[j],unit)
        ax[j].set_xlim(-.5,3.5)
    ax[0].set_ylim(1000,1880);ax[1].set_ylim(86,388)
    f.supxlabel('8192 trials. Dots are busy system samples across kernels. Bars indicate medians.',fontsize=8.6,color='#526476')
    put(f,'15_load')
def errors():
    z=r('full_decomposition').set_index('name')
    keys=['fp','cast','onlyA','rot','L86','w64','three','scaled','adaptive']
    f,ax=plt.subplots(figsize=(8.15,4.2))
    for i,(name,label,col,mark) in enumerate([('rf_encoding','Encoding',blue,'s'),('rf_reduction','Device vs decoded',teal,'^'),('rf','Total',orange,'o')]):
        v=z.loc[keys,name].to_numpy();v[v==0]=np.nan
        ax.scatter(np.arange(len(keys))+(i-1)*.21,v,c=col,marker=mark,label=label,s=45,zorder=3)
    ax.set_yscale('log');ax.set_ylim(3.5e-8,1.7e-3)
    ax.set_xticks(np.arange(len(keys)),['FP32','Single','A only','rot128','λ = 86','W64','Three','Scaled','Guarded'],rotation=18,ha='right')
    ax.set_ylabel('Frobenius error / reference norm')
    title(ax,'Encoding and reduction on all 67,108,864 entries');legend(ax)
    note(ax,'FP32 has zero encoding error. The two error matrices add before taking the norm.')
    put(f,'16_decomposition')
def mixture(paper=False):
    w=r('subset_summary').query('k==4096')
    keys=['normal_normal']+[f'mix{j}_mix{j}' for j in [25,50,75,90,99]]+['half_half']
    h=[0,25,50,75,90,99,100]
    f,ax=plt.subplots(figsize=(3.48,1.83) if paper else (7.35,4.05))
    for q in (['rot','D64','D853','w64'] if paper else ['rot','L86','D64','D853','w64','three','fp']):
        v=w[w.name==q].set_index('kind').loc[keys]
        label,col,m,ls=styles[q]
        if q=='D853':label='D(256/3)'
        ax.plot(range(7),v.rf*1e6,label=label,c=col,marker=m,ls=ls,lw=1.1 if paper else 1.9,ms=3 if paper else 5)
    ax.set_xticks(range(7),[str(v) for v in h])
    ax.set_xlabel('Entries rounded to binary16 per input (%)' if paper else 'Probability of replacing an entry by its nearest FP16 value (%)')
    ax.set_ylabel('Error (ppm)' if paper else 'Relative Frobenius error (ppm)')
    if paper:
        ax.set_ylim(0,8);ax.legend(loc='upper right',ncol=2,borderaxespad=.1,handlelength=2.5,columnspacing=1.2)
    else:
        title(ax,'Accuracy as more entries lie on the FP16 grid')
        ax.set_ylim(0,7.6);legend(ax,4)
        note(ax,'128² output, K = 4096. Three seeds. Probabilities use equally spaced labels.')
    put(f,'subset' if paper else '17_subset',paper)
def thresholds():
    w=r('target_decisions');f,axes=plt.subplots(1,2,figsize=(8.8,4.7),sharey=True)
    keys=['normal','signed','chol','narrow','half','mag-6','mag5','cancel2','cancel']
    labs=['Normal','Signed','Positive','Narrow','FP16-exact','Scale 10⁻⁶','Scale 10⁵','Cancel 10⁻²','Cancel 10⁻⁵']
    for ax,eps in zip(axes,[1e-5,1e-6]):
        z=w[(w.criterion=='abs_rf')&(w.limit==eps)].set_index(['kind','k'])
        for j,k in enumerate([128,512,2048,8192]):
            for i,law in enumerate(keys):
                v=z.loc[(law,k)]
                if v.winner=='none':lab='None';col='#55213b'
                elif v.rot=='none':lab='Fail';col='#ebeef0'
                elif pd.isna(v.rot_speed):lab='No FP';col='#495d80'
                else:
                    lab=f'{v.rot_speed:.2f}×';col=teal if v.rot_speed>1 else '#c2d5df'
                ax.add_patch(Rectangle((j-.5,i-.5),1,1,fc=col,ec='white',lw=1.2))
                ax.text(j,i,lab,ha='center',va='center',fontsize=8.4,color=navy if col.startswith(('#c2','#eb')) else 'white')
        ax.set_xlim(-.5,3.5);ax.set_ylim(len(keys)-.5,-.5);ax.grid(False)
        ax.set_xticks(range(4),['128','512','2048','8192']);ax.set_yticks(range(len(keys)),labs);ax.set_xlabel('K')
        for spine in ax.spines.values():spine.set_visible(False)
        title(ax,'Error ≤ '+('10⁻⁵' if eps==1e-5 else '10⁻⁶'))
    f.supxlabel('rot128 vs eligible FP32 at 1024 × 1024. Fail = rot128 missed the limit. None = all 15 methods missed it.',fontsize=8.6,color='#526476')
    put(f,'18_thresholds')
def guards():
    w=r('guard_summary')
    tt=r('guard_times').query("condition=='full' and m==4096").set_index('name')
    keys=['rot','fixed','inverse','globalmax','outer','kcommon','kinverse']
    rows=['normal','tiny','huge','tilted','pair','changing','outer','outerTiny','unbalanced']
    names=['Normal','Both ×10⁻⁶','Both ×10⁵','A ×2⁴⁰, B ×2⁻⁴⁰','K pairs ±80','K sums vary','Outer ±24','Outer tiny','Severe cancellation']
    vals=w.pivot(index='kind',columns='name',values='rf').loc[rows,keys].values
    f,ax=plt.subplots(figsize=(8.55,4.55))
    heat(ax,vals,names,['Plain','Fixed','Reciprocal','Global','Outer','K common','K inverse'],lo=-6,hi=0,fontsize=8.4)
    title(ax,'Device scaling on 512 × 512 × 1024 products')
    ax.text(0,-.115,'Relative Frobenius error, median over three seeds. NF denotes nonfinite output. Colors saturate at one.',fontsize=8.6,transform=ax.transAxes)
    put(f,'19_guard')
def envelopes(paper=False):
    t=r('theory/integer_lambda')
    v=r('theory/dyadic_grid').sort_values('lam')
    w=r('theory/weighted_integer')
    assert w.method.str.slice(1).astype(int).tolist()==t.method.str.slice(1).astype(int).tolist()
    x=t.method.str.slice(1).astype(int).to_numpy()
    u=2**-11;g=(x-1)*u*u+(2*u+u*u)*(1+(x-1)*u)**2/x
    f,ax=plt.subplots(figsize=(3.48,1.85) if paper else (7.35,4.0))
    ax.plot(x,1e6*g,c=navy,lw=1.1 if paper else 1.6,ls='--',label='Bound')
    ax.plot(x,1e6*w.worst_relative,c='#7c4e97',lw=1.15 if paper else 1.7,ls='-.',label='Weighted')
    ax.plot(x,1e6*t.worst_relative,c=orange,lw=1.25 if paper else 1.8,label='Rotation')
    ax.plot(v.lam,1e6*v.worst_relative,c=teal,lw=.95 if paper else 1.55,label='Dual')
    a=t.loc[t.worst_relative.idxmin()];b=v.loc[v.worst_relative.idxmin()]
    assert int(a.method[1:])==90 and b.j==104
    ax.scatter([90,b.lam],[1e6*a.worst_relative,1e6*b.worst_relative],s=18 if paper else 40,c=[orange,teal],zorder=5)
    aw=w.loc[w.worst_relative.idxmin()]
    assert int(aw.method[1:])==69
    ax.scatter([69],[1e6*aw.worst_relative],s=16 if paper else 36,c=['#7c4e97'],zorder=5)
    ax.set_xlim(28,156);ax.set_ylim(24,47)
    ax.set_xticks([32,64,96,128,156])
    ax.set_xlabel('λ or q');ax.set_ylabel('Worst error (ppm)' if paper else 'Worst relative error (ppm)')
    if paper:
        ax.legend(ncol=4,loc='upper center',borderaxespad=.16,handlelength=1.5,handletextpad=.35,columnspacing=.7)
    else:
        title(ax,'Exact-decoding extrema across coefficient families')
        ax.legend(loc='upper center',ncol=4)
        for label,x0,y0,xx,yy,color in [('90',90,1e6*a.worst_relative,110,26.2,orange),
                                         ('1024 / 13',b.lam,1e6*b.worst_relative,49,26.2,teal),
                                         ('63.95',63.945,1e6*g[x==64][0],63,36,navy),
                                         ('69',69,1e6*aw.worst_relative,49,37.0,'#7c4e97')]:
            ax.annotate(label,xy=(x0,y0),xytext=(xx,yy),ha='center',color=color,arrowprops=dict(arrowstyle='->',color=color))
        note(ax,'Range shown 28–156. Grid extrema use binary32 encoding. The bound assumes ideal arithmetic.')
    put(f,'extrema' if paper else '20_scalar_bounds',paper)
def embedded():
    with plt.rc_context({'font.size':8.2,'axes.labelsize':8.2,'xtick.labelsize':7.7,'ytick.labelsize':7.7,'legend.fontsize':7.3,
                         'axes.labelpad':2,'figure.constrained_layout.h_pad':.02,'figure.constrained_layout.w_pad':.02}):
        envelopes(True);mixture(True)
if __name__=='__main__':
    for fn in (schematic,batch_local,rates,errors,mixture,thresholds,guards,envelopes,embedded):fn()
