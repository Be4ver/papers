"""Additions from P20 and following protocols. Independent from primary training."""
from plots_finish import *
def phi():
    t=r('theory/weight_net')
    f,(a,b)=plt.subplots(1,2,figsize=(9.4,3.87),gridspec_kw={'width_ratios':[1.25,1]})
    for key,lab,color,marker,ls in [('W64','Fixed 1/64',navy,'o','-'),('pelld',r'Fixed $\sqrt{2}-1$',teal,'^','-'),
                    ('moving',r'$1 / 2^{\lceil t/2\rceil}$',orange,'s','-'),('rational','Fixed 17/41',gold,'d','--')]:
        p=t[t.kind==key]
        a.plot(p.t,-np.log2(p.phi),color=color,label=lab,marker=marker,ms=3,ls=ls,markevery=2)
        b.plot(p.t,p.phi/p.u,color=color,label=lab,marker=marker,ms=3,ls=ls,markevery=2)
    for axis,title in [(a,'Absolute cost'),(b,'Cost divided by u')]:
        axis.set_xticks([11,15,19,23,27,31,33]);axis.set_xlabel('Channel significand bits t')
        axis.set_title(title,pad=10)
    a.set_ylabel(r'$-\log_2 \Phi_d(u)$  (bits)');a.set_ylim(13,52)
    a.legend(loc='upper left',ncol=1,fontsize=8.4)
    b.set_yscale('log',base=2);b.set_ylabel(r'$\Phi_d(u)/u$');b.set_ylim(2**-18,2**-3.9)
    b.annotate('Coincide at t = 11',xy=(11,1/64),xytext=(11.4,2**-11.8),fontsize=8.5,color=navy,
        arrowprops=dict(arrowstyle='->',color=navy,connectionstyle='arc3,rad=-.2'))
    sethead(f,'A single bit width can conceal different asymptotic orders',
         'Exact minimization of the residue cost. The theorem bounds the minimax absolute error between Φ/8 and 17Φ on [1, 2].')
    put(f,'27_weight_net')
def paired():
    t=r('matched_effects')
    rows=[('normal','normal_k','Normal · flip K'),('abs','abs_k','Positive · flip K'),
      ('abs','rank_sign','Positive · row, K, column flips'),('abs','one_signed','Positive · signed B'),
      ('abs','normal','Positive · signed A and B'),('chol','chol_signed','Uniform · signed A and B'),
      ('flat_exp','split_exp','Reciprocal K scaling'),('normal','normal_half','Normal · round to half')]
    cols=[('fp','FP32'),('half_nd','Half\nND'),('half_pk','Half\npacked'),('rot_s1','Dual\nprepared'),('rot','Dual\nfull'),('three','Three\nfull')]
    f,a=plt.subplots(figsize=(9.35,4.28))
    g=t.pivot(index=['left','right'],columns='name',values='ratio')
    p=100*(g.loc[[(k,h) for k,h,_ in rows],[v for v,_ in cols]].to_numpy()-1)
    a.grid(False)
    a.imshow(p,aspect='auto',cmap='RdBu_r',norm=mc.TwoSlopeNorm(vmin=-12,vcenter=0,vmax=12))
    a.set_yticks(np.arange(len(rows)),[h for _,_,h in rows]);a.set_xticks(np.arange(len(cols)),[h for v,h in cols])
    a.xaxis.tick_top()
    a.tick_params(axis='both',length=0,pad=7)
    for i,row in enumerate(p):
        for j,v in enumerate(row):
            a.text(j,i,f'{v:+.1f}%',fontsize=9.2,color='white' if abs(v)>7 else '#102537',va='center',ha='center')
    for edge in a.spines.values():edge.set_visible(False)
    sethead(f,'Changing signs and exponents can change latency',
       '8192³, median of three paired changes, 123 calls per process. Red means slower. Matched variants share the original seed.')
    put(f,'28_paired_inputs')
def traffic():
    f,(a,b)=plt.subplots(1,2,figsize=(9.4,4.1),gridspec_kw={'width_ratios':[1.08,1]})
    x=r('pin_profile')
    keys=['nd','nz','fp','rot']
    names=['Half ND','Half packed','FP32 ND','Dual packed']
    i=np.arange(len(keys))
    for j,(suf,lab,c) in enumerate([('_0040','No reuse',navy),('_0041','Prefix',teal),('_0042','Suffix',orange)]):
        z=x.set_index('label').loc[['final_p21_'+k+suf for k in keys]]
        t=z.task_us.to_numpy()
        if j==0:base=t
        p=i+(j-1)*.23
        a.barh(p,100*t/base-90,left=90,height=.208,color=c,label=lab)
        for y,v in zip(p,100*t/base):
            a.text(v+.23,y,f'{v:.1f}',va='center',ha='left',fontsize=8,color=c)
    a.set_yticks(i,names);a.set_ylim(3.6,-.98);a.axvline(100,c=gray,lw=.75)
    a.legend(loc='upper left',ncol=3,fontsize=8.2,handlelength=1.0,columnspacing=1.35)
    a.set_xlim(90,103.6);a.set_xticks([90,92,94,96,98,100]);a.set_xlabel('Task duration relative to no reuse (%)')
    a.grid(False);a.grid(visible=True,axis='x');a.set_title('Retaining ten narrow panels',pad=10)
    z=r('rect_profile').set_index('label')
    for key,tag,c,m in zip(keys,names,[gold,teal,navy,orange],['s','^','o','D']):
        g=z.loc[['final_p22_'+key+'_'+v for v in ['20','40','60']]]
        b.plot(i[:3],g.cube,label=tag,marker=m,color=c)
    b.set_title('Balanced edge tiles',pad=10);b.set_ylim(25,105);b.set_yticks([30,45,60,75,90,100])
    b.set_xticks([0,1,2],['224 × 144','192 × 160','176 × 176']);b.set_xlim(-.20,2.2)
    b.set_ylabel('Cube active share (%)');b.set_xlabel('Maximum output tile shape')
    b.legend(loc='center right',fontsize=8.2,ncol=2)
    sethead(f,'Less GM-to-L1 traffic need not mean better throughput',
       '8192³ profiler replays. Left, constant shape and schedule. Right, each shape reads 1–2% fewer bytes than 256 × 128.')
    put(f,'29_traffic')
def arithmetic():
    c=r('theory/weighted_merges')
    n=r('p23/normalized')
    assert len(n)==354
    f,(a,b)=plt.subplots(1,2,figsize=(9.35,3.85),gridspec_kw={'width_ratios':[1,1.04]})
    q=c.q.to_numpy()
    for k,m,col,lab in [(0,'o',orange,'Direct'),(1,'_',teal,'Difference')]:
        t=n[n.difference==k].sort_values('q')
        a.scatter(t.q,100*t.mismatch/t.outputs,s=10 if k==0 else 18,c=col,marker=m,label=lab,alpha=.92)
    a.set_xlabel('Integer denominator q');a.set_xticks([16,48,80,112,144,176,192])
    a.set_ylabel('Incorrect products (%)');a.set_ylim(-2,55)
    a.set_xlim(10,198);a.legend(loc='upper left',ncol=2,fontsize=8)
    a.set_title('One nonzero product, M = U',pad=8)
    a.annotate('q = 69',xy=(69,100*225348/1048576),xytext=(38,8),fontsize=8.5,color=navy,
        arrowprops=dict(arrowstyle='->',color=navy))
    t=r('weight_differences')
    labels=['FP16 grid','Normal','Positive U','Cancellation']
    keys=['half','normal','chol','cancel']
    for j,(v,lab,color) in enumerate([(64,'64',navy),(69,'69',orange),(86,'86',teal),(90,'90',gold)]):
        u=t[t.q==v].groupby('kind')[['changed','num']].sum()
        tv=100*u.changed/u.num
        xx=np.arange(4)+.195*(j-1.5)
        b.bar(xx,tv.loc[keys],color=color,label=lab,width=.18)
    b.set_xticks(np.arange(4),labels,fontsize=8);b.set_ylabel('Outputs with different bits (%)')
    b.set_ylim(0,100)
    b.set_title('Changing only the FP32 merge',pad=8)
    b.legend(ncol=4,loc='upper center',title='Denominator',title_fontsize=8.6,columnspacing=1.1,handlelength=1)
    b.set_xlabel('128² outputs, four K values, three seeds')
    sethead(f,'Equal real formulas can disagree after rounding',
       'Left, 1,048,576 significand pairs per q on the NPU. Right, bit differences between the two forms, irrespective of error size.')
    put(f,'30_weighted_merge')
def weights():
    full=r('weight_full_summary').set_index('name')
    v=r('weight_by_case').pivot(index='kind',columns='k',values='WD_to_rotation')
    labels={'normal':'Normal','signed':'U(−1, 1)','laplace':'Laplace','log6':'Log range 10⁶',
       'pos':'U(0, 1)','chol':'U(0.1, 1.1)','cancel':'Cancellation','mag-4':'Scale 10⁻⁴','half':'FP16 grid','narrow':'Narrow'}
    f,(a,b)=plt.subplots(1,2,figsize=(9.75,4.25),gridspec_kw={'width_ratios':[1.03,1]})
    t=v.loc[list(labels)].to_numpy()
    b.grid(False)
    # Ratios <1 mean the best differential weighted form had smaller error.
    b.imshow(t,aspect='auto',cmap='RdBu_r',norm=mc.TwoSlopeNorm(vmin=.05,vcenter=1,vmax=1.8))
    b.set_yticks(range(len(labels)),labels.values());b.set_xticks(range(4),v.columns)
    b.tick_params(axis='both',length=0)
    for i,row in enumerate(t):
        for j,x in enumerate(row):
            b.text(j,i,f'{x:.3f}',fontsize=8.5,color='white' if x<.48 or x>1.46 else '#15293a',ha='center',va='center')
    for edge in b.spines.values():edge.set_visible(False)
    b.set_xlabel('Reduction length K   ·   below 1 favors WD')
    b.set_title('Best WD / best rotation error',pad=12)
    xx=np.arange(4)
    vals=[64,69,86,90]
    for j,(stem,lab,col,mrk) in enumerate([('L','Rotation',orange,'o'),('W','Direct W',purple,'s'),('WD','Difference WD',teal,'^')]):
        sub=full.loc[[stem+str(x) for x in vals]]
        a.plot(xx+(j-1)*.085,sub.rf_median*1.e6,c=col,label=lab,marker=mrk,ms=6,lw=1.4,
               ls=['-','--',':'][j])
    a.axhline(1.e6*full.at['rot','rf_median'],color=navy,lw=1.2,ls='--')
    a.text(3.2,1.e6*full.at['rot','rf_median']+.009,'rot128',ha='right',fontsize=8.3,color=navy)
    a.set_xticks(xx,vals);a.set_ylabel('Relative Frobenius error (ppm)')
    a.set_ylim(4.98,5.46)
    a.set_xlabel('Candidate λ or q')
    a.set_title('Full 8192³, standard normal inputs',pad=12)
    a.legend(loc='upper center',ncol=3,fontsize=8.1,columnspacing=.9,handlelength=1.6)
    sethead(f,'The benefit of weighted encoding depends on the input',
            'Three-seed medians. Right, 128 × 128 outputs. Each family takes its lowest error over the same four candidates after testing.')
    put(f,'31_weighted')
def terms():
    f,(a,b)=plt.subplots(1,2,figsize=(10.75,4.12),gridspec_kw={'width_ratios':[.88,1.32]})
    t=r('term_times').query('n==8192 and condition=="device"').set_index('name')
    labels={'fp':'FP32','rot':'rot128','three':'One sum','scaled_tail':'Two sums',
            'term_array':'Three · array','term_ring':'Three · ring','guard_ring':'Guarded ring'}
    colors=[navy,orange,gray,blue,purple,teal,teal]
    v=t.loc[list(labels)]
    y=np.arange(len(v))[::-1]
    a.hlines(y,v.p10_us/1000,v.p90_us/1000,colors=colors,lw=2.0)
    a.scatter(v.median_us/1000,y,s=33,c=colors,zorder=3)
    for i,row in enumerate(v.itertuples()):
        a.text(18.6,y[i],f'{row.median_us/1000:.2f}',fontsize=8.5,ha='right',va='center',color=colors[i])
    a.set_yticks(y,labels.values());a.set_ymargin(.092)
    a.set_xlabel('Device time (ms)   ·   median and P10–P90')
    a.set_xticks(range(10,18,2));a.set_xlim(8.8,18.8)
    a.grid(False,axis='y');a.grid(True,axis='x')
    a.set_title('8192³, normal inputs',pad=12)
    data=r('term_summary').query('k==256').pivot(index='kind',columns='name',values='rf')
    tags={'normal':'Normal','chol':'U(0.1, 1.1)','half':'FP16 grid','mag-4':'Scale 10⁻⁴','mag-6':'Scale 10⁻⁶',
          'cancel':'Cancellation','ties':'32784 ties','big':'Scale 10⁵','imbalanced':'Imbalance'}
    keys=['fp','rot','three','s11','term','guard']
    heat(b,data.loc[list(tags),keys].values,list(tags.values()),['FP32','rot128','One','×2048','×4096','Guard'],lo=-7,hi=0,fontsize=7.8)
    b.set_title('256³, relative Frobenius error',pad=12)
    b.set_xlabel('Last three columns use independent reductions')
    sethead(f,'Separating the three sums costs time and can improve accuracy',
       'Three processes and seeds. One sum uses unscaled residuals. Two sums combine the scaled corrections. NF denotes nonfinite output.')
    put(f,'32_reductions')

def prefix():
    x=r('hybrid_times')
    v=r('hybrid_pmu').set_index('label')
    assert (v.filter(like='_diff_B').abs().max()==0).all()
    f,(a,b)=plt.subplots(1,2,figsize=(9.65,3.95),gridspec_kw={'width_ratios':[1.26,1]})
    tags=['Direct ND','Serial B','Concurrent B','Concurrent A','Concurrent A + B']
    y=np.arange(5)[::-1]
    for q,case,c,mark,base,lab,off in [('nd','native',navy,'o','half_nd','FP16',.115),('fp','device',orange,'s','fp','FP32',-.115)]:
        block=x[x.condition==case].set_index('name')
        vals=block.loc[[base]+[q+'_'+k for k in ('serial','hybrid','mask1','mask3')]]
        med=vals.median_us.iloc[0]
        a.errorbar(100*(vals.median_us/med-1),y+off,
            xerr=100*np.array([vals.median_us-vals.p10_us,vals.p90_us-vals.median_us])/med,
            fmt=mark,c=c,markersize=6,elinewidth=1.55,capsize=3,label=lab)
    a.set_yticks(y,tags);a.set_ylim(-.62,4.9);a.grid(False,axis='y');a.grid(True,axis='x')
    a.set_xlim(-6.5,14.6);a.axvline(0,c=gray,ls='--',lw=.8);a.legend(ncol=2,loc='upper right')
    a.set_title('Device latency vs direct ND',pad=9)
    a.set_xlabel('Change from each ND median (%), P10–P90')
    keys=['nd_serial_ar_cube','nd_hybrid_ar_head','fp_serial_ar_cube','fp_hybrid_ar_head']
    z=v.loc[['final_p25_'+k for k in keys]]
    x1=np.array([0,1,2.6,3.6])
    for off,k,txt,c in [(-.18,'aic_cube_pct','Cube',teal),(.18,'aic_mte2_pct','MTE2',gold)]:
        bars=b.bar(x1+off,z[k],width=.34,color=c,label=txt)
        b.bar_label(bars,fmt='%.0f',fontsize=8,padding=2)
    b.set_xticks(x1,['Serial','MIX','Serial','MIX'])
    b.set_xlabel('FP16, 512 columns       FP32, 1024 columns')
    b.set_ylabel('Activity (%)');b.set_ylim(0,130);b.set_yticks([0,25,50,75,100])
    b.set_title('First tile group, B relayout',pad=9);b.legend(ncol=2,loc='upper center')
    sethead(f,'Overlapping B relayout slows the first group of output tiles',
        '8192³. Left, 123 calls per plan. Right, separate 1.8 GHz counter replays. Matrix and load pipelines can be active together.')
    put(f,'33_prefix')


def continuous():
    s=r('continuous_bins')
    f,(a,b)=plt.subplots(1,2,figsize=(9.65,3.84))
    for ax,methods in [(a,[('half_nd','ND',navy,'o'),('half_pk','Prepacked',blue,'s')]),
                       (b,[('rot','With encoding',orange,'o'),('rot_s1','Pre-encoded',teal,'s')])]:
        for k,label,col,m in methods:
            t=s[s.name==k].groupby('position').median_us
            x=np.arange(1,13)
            assert (t.size()==9).all()
            ax.fill_between(x,t.min().to_numpy()/1e3,t.max().to_numpy()/1e3,color=col,alpha=.12,lw=0)
            ax.plot(x,t.median().to_numpy()/1e3,color=col,marker=m,ms=3.5,label=label)
        for ref in ([4.5] if ax is a else [9,10]):
            ax.axhline(ref,color=gray,ls=':',zorder=-1)
            ax.text(.65,ref+(.02 if ax is a else .04),f'{ref:g} ms',ha='right',fontsize=8,color=gray)
        ax.set_xlim(-1.4,12.35);ax.set_xticks([1,3,5,7,9,11,12])
        ax.set_xlabel('Position in run (41 calls per bin)')
        ax.legend(ncol=2,loc='upper center',fontsize=8.5,columnspacing=.9,handlelength=1.7)
    a.set_ylim(4.1,5.6);b.set_ylim(8.7,11.65)
    a.set_ylabel('Event latency (ms)');a.set_title('Native FP16 inputs',pad=8)
    b.set_title('rot128 from FP32 inputs',pad=8)
    sethead(f,'Long runs of the same kernel miss the latency targets',
        '8192³. Medians across nine runs of 492 consecutive calls per plan. Bands span the nine bin medians at each position.')
    put(f,'34_continuous')

def square():
    s=r('square_summary')
    f,(a,b)=plt.subplots(1,2,figsize=(9.6,3.82),gridspec_kw={'width_ratios':[1.,1.08]})
    n=sorted(s.n.unique())
    ax=np.arange(len(n))
    for key,label,col,marker,ls in [('iid','Independent',blue,'o','-'),('plus','Paired +',teal,'s','--'),('minus','Paired −',orange,'^',':')]:
        t=s[s.law==key].sort_values('n')
        a.plot(ax,t.ratio,color=col,marker=marker,ls=ls,label=label,ms=4)
    a.axhline(1,color=gray,ls=':',lw=1)
    a.set_ylim(.45,1.88)
    a.set_xlabel('Order of new square matrix')
    a.set_ylabel('Speedup over fastest FP32')
    a.legend(ncol=1,loc='lower right',fontsize=8.4,handlelength=2.)
    a.set_title('rot128 with encoding',pad=8)
    for key,tag,color,mark in [('rot_rf','rot128',orange,'o'),('fp_rf','FP32',navy,'s')]:
        for kind,tit,li in [('plus','+','--'),('minus','−','-')]:
            row=s[s.law==kind].sort_values('n')
            b.plot(ax,row[key],color=color,ls=li,marker=mark,ms=4,
                   markerfacecolor=color if kind=='minus' else 'white',label=tag+'  '+tit)
    b.set_yscale('log');b.set_ylim(1e-7,.45)
    b.set_ylabel('Relative Frobenius error')
    b.set_title('Same magnitudes, opposite signs',pad=8)
    b.set_xlabel('Order of new square matrix')
    b.legend(ncol=2,loc='center',fontsize=8.5)
    for q in [a,b]:q.set_xticks(ax,[str(k) for k in n],rotation=32,ha='right')
    sethead(f,'Frozen schedules on eight additional matrix orders',
         'Three seeds. Full errors for 768 and 1280, then 256 × 256 outputs using all K. Paired − cancels the repeated contraction.')
    put(f,'35_transfer')
if __name__=='__main__':
    for fn in (sys.argv[1:] or ['phi','paired','traffic','arithmetic','weights','terms','prefix','continuous','square']):globals()[fn]()
