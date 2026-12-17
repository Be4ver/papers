__aicore__ inline void drive24(int op,int slots,bool trace,uint64_t &wait,uint64_t &drain) {
        const int nx=M/BM,ny=N/BN,total=nx*ny,g=GetBlockIdx(),cores=GetBlockNum();
        if(g>=total) return;
        const int na=M*K,nb=N*K,area=BM*BN;
        int i=0,af,bf,co;
        point(g,0,0,0,nx,ny,af,bf,co);
        for(int t=g;t<total;t+=cores,i++) {
            const int j=i%slots,po=(g*slots+j)*3*area;
            int an=0,bn=0,cn=0;
            const bool more=t+cores<total;
            if(more)point(t+cores,0,0,0,nx,ny,an,bn,cn);
            if(i>=slots) {
                uint64_t start=0;
                if(trace)start=GetSystemCycle();
                CrossCoreWaitFlag(8+j);
                if(trace)wait+=GetSystemCycle()-start;
            }
            piped(af,bf+nb,po,af+na,bf,true,i==0);
            piped(af+na,bf,po+area,af+na,bf+nb,true,false);
            piped(af+na,bf+nb,po+2*area,an,bn+nb,more,false);
            CrossCoreSetFlag<2,PIPE_FIX>(3+j);
            af=an;bf=bn;
        }
        uint64_t start=0;
        if(trace) start=GetSystemCycle();
        for(int r=max(0,i-slots);r<i;r++)CrossCoreWaitFlag(8+r%slots);
        if(trace)drain=GetSystemCycle()-start;
    }
