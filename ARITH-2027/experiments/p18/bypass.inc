// P18 independent local events. The body is reached only for 128x256 / 256x128.
    int fmt=0,direct=0;
    __aicore__ inline void copy_init() {
        if(direct) {
            SetFlag<HardEvent::M_MTE2>(3);
            SetFlag<HardEvent::M_MTE2>(4);
        }
    }
    __aicore__ inline void copy_end() {
        if(direct) {
            WaitFlag<HardEvent::M_MTE2>(3);
            WaitFlag<HardEvent::M_MTE2>(4);
        }
    }
    __aicore__ inline void stage18(int af,int bf,int k) {
        int s=top;
        top=s+1==S?0:s+1;
        WaitFlag<HardEvent::MTE1_MTE2>(s);
        if(!(direct&1)) DataCopy(ax[s*BM*L],A[af+k*BM],BM*L);
        if(!(direct&2)) DataCopy(bx[s*BN*L],B[bf+k*BN],BN*L);
        SetFlag<HardEvent::MTE2_MTE1>(s);
    }
    __aicore__ inline void body18(int af, int bf,int co,int an,int bn,bool more,bool first) {
        constexpr uint16_t ZA=BM*TK*R/512,ZB=BN*TK*R/512;
        LoadData2DParams ap{0,ZA,1,0,0,false,0};
        LoadData2DParams bp{0,ZB,1,0,0,false,0};
        LoadData3DParamsV2Pro p;
        p.channelSize=TK;
        p.extConfig=(uint64_t(BM)<<16)|TK;
        LoadData3DParamsV2Pro q;
        q.channelSize=BN;
        q.extConfig=(uint64_t(TK)<<16)|BN;
        q.fMatrixCtrl=true;
        bool cached=direct!=3;
        int s=top,adv=S-1;
        if(cached) {
            if(first) {
                for(int i=0;i<adv;i++) stage18(af,bf,i*L);
            } else s=(s+S-adv)%S;
        }
        for(int k=0;k<E;k+=L) {
            if(cached) {
                int future=k+adv*L;
                if(future<E) stage18(af,bf,future);
                else if(more) stage18(an,bn,future-E);
            }
            for(int d=0;d<L;d+=TK) {
                int t=micro;micro=1-t;
                auto la=ay[t*(32768/R)];
                auto lb=by[t*(32768/R)];
                if(direct) {
                    WaitFlag<HardEvent::M_MTE2>(t+3);
                    if(direct&1) LoadData<T>(la,A[af+(k+d)*BM],ap);
                    if(direct&2) LoadData<T>(lb,B[bf+(k+d)*BN],bp);
                    SetFlag<HardEvent::MTE2_M>(t);
                }
                if(cached) {
                    if(!d) WaitFlag<HardEvent::MTE2_MTE1>(s);
                    WaitFlag<HardEvent::M_MTE1>(t+3);
                    if(!(direct&2)) {
                        if(fmt&2) LoadData<T>(lb,bx[(s*L+d)*BN],bp);
                        else LoadData<T>(lb,bx[s*BN*L+d*C0],q);
                    }
                    if(!(direct&1)) {
                        if(fmt&1) LoadData<T>(la,ax[(s*L+d)*BM],ap);
                        else LoadData<T>(la,ax[(s*L+d)*BM],p);
                    }
                    if(d+TK==L) SetFlag<HardEvent::MTE1_MTE2>(s);
                    SetFlag<HardEvent::MTE1_M>(t);
                }
                if(direct) WaitFlag<HardEvent::MTE2_M>(t);
                if(cached) WaitFlag<HardEvent::MTE1_M>(t);
                MmadParams mm;
                mm.m=BM;mm.n=BN;mm.k=TK;mm.unitFlag=k+d+TK==E?3:2;
                if(k+d==0) {
                    WaitFlag<HardEvent::FIX_M>(0);
                    Mmad(cz,la,lb,mm);
                } else {
                    mm.cmatrixInitVal=false;
                    Mmad(cz,la,lb,cz,mm);
                }
                if(direct) SetFlag<HardEvent::M_MTE2>(t+3);
                if(cached) SetFlag<HardEvent::M_MTE1>(t+3);
            }
            if(cached) s=(s+1==S)?0:s+1;
        }
        retire(co);
    }
