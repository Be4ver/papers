// Include only in ar_tail. All out transfers into a compact per-group GM ring.
    __aicore__ inline void plain19(int af,int bf,int co) {
        const int steps=K/L, d=style==5?min(steps,S-1):1;
        for(int i=0;i<d;i++)planeLoad(i,af,bf,i*L,0,0);
        for(int i=0,k=0;i<steps;i++,k+=L) {
            const int s=i%S;
            if(i+d<steps)planeLoad((i+d)%S,af,bf,k+d*L,0,0);
            WaitFlag<HardEvent::MTE2_MTE1>(s);
            // The main and cross products use the same, non-overlapping 2L slots.
            for(int w=0;w<L;w+=TK)
                inner(s,w,w,k+w==0,k+w+TK==K,w+TK==L,-1,-1,s*BM*L,s*BN*L);
        }
        retire(co);
    }
    __aicore__ inline void drive19(int op,int slots,bool trace,uint64_t &wait,uint64_t &drain) {
        const int nx=M/BM,ny=N/BN,total=nx*ny,g=GetBlockIdx(),cores=GetBlockNum();
        if(g>=total) return;
        const int na=M*K,nb=N*K,area=BM*BN;
        int i=0,af,bf,co;
        point(g,0,0,0,nx,ny,af,bf,co);
        for(int t=g;t<total;t+=cores,i++) {
            const int j=i%slots,po=(g*slots+j)*2*area;
            int an=0,bn=0,cn=0;
            const bool more=t+cores<total;
            if(more)point(t+cores,0,0,0,nx,ny,an,bn,cn);
            if(i>=slots) {
                uint64_t start=0;
                if(trace)start=GetSystemCycle();
                CrossCoreWaitFlag(8+j);
                if(trace)wait+=GetSystemCycle()-start;
            }
            if(op==6) {
                piped(af,bf,po,af+na,bf+nb,true,i==0);
                piped(af+na,bf+nb,po+area,an,bn,more,false);
            } else {
                planeTile(af,bf,po,na,nb,7);
                plain19(af+na,bf+nb,po+area);
            }
            CrossCoreSetFlag<2,PIPE_FIX>(3+j);
            af=an;bf=bn;
        }
        uint64_t start=0;
        if(trace) start=GetSystemCycle();
        for(int r=max(0,i-slots);r<i;r++)CrossCoreWaitFlag(8+r%slots);
        if(trace)drain=GetSystemCycle()-start;
    }
