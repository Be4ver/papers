// P16. The two legal depth/stage pairs each give eight microsteps per full cycle.
    int cycleOrder,delta;
    template<int D, bool NZ>
    __aicore__ inline void issue(int slot,int fa,int fb,int k0) {
        const int oa=BM==128?(slot+1)*delta:0;
        const int ob=BN==128?(slot+1)*delta:0;
        auto ga=ax[slot*BM*D+oa];
        auto gb=bx[slot*BN*D+ob];
        WaitFlag<HardEvent::MTE1_MTE2>(slot);
        if constexpr(NZ) {
            if((cycleOrder-1)&1) DataCopy(gb,B[fb+k0*BN],D*BN);
            DataCopy(ga,A[fa+k0*BM],D*BM);
            if(!((cycleOrder-1)&1)) DataCopy(gb,B[fb+k0*BN],D*BN);
        } else {
            Nd2NzParams ca{1,BM,D,0,(uint16_t)E,BM,1,1};
            Nd2NzParams cb{1,D,BN,0,(uint16_t)N,D,1,1};
            if((cycleOrder-1)&1) DataCopy(gb,B[fb+k0*N],cb);
            DataCopy(ga,A[fa+k0],ca);
            if(!((cycleOrder-1)&1)) DataCopy(gb,B[fb+k0*N],cb);
        }
        SetFlag<HardEvent::MTE2_MTE1>(slot);
    }
    template<int D>
    __aicore__ inline void step(int s,int off,bool first,bool final) {
        const int t=(off/TK)&1;
        auto la=ay[t*(32768/R)];
        auto lb=by[t*(32768/R)];
        LoadData3DParamsV2Pro pa;
        pa.channelSize=TK;
        pa.extConfig=(uint64_t(BM)<<16)|TK;
        LoadData3DParamsV2Pro pb;
        pb.channelSize=BN;
        pb.extConfig=(uint64_t(TK)<<16)|BN;
        pb.fMatrixCtrl=true;
        const int ai=(s*D+off)*BM+(BM==128?(s+1)*delta:0);
        const int bi=s*BN*D+off*C0+(BN==128?(s+1)*delta:0);
        WaitFlag<HardEvent::M_MTE1>(t+3);
        if(cycleOrder<=2) LoadData<T>(lb,bx[bi],pb);
        LoadData<T>(la,ax[ai],pa);
        if(cycleOrder>2) LoadData<T>(lb,bx[bi],pb);
        if(off+TK==D) SetFlag<HardEvent::MTE1_MTE2>(s);
        SetFlag<HardEvent::MTE1_M>(t);
        MmadParams mm;
        mm.m=BM;mm.n=BN;mm.k=TK;mm.unitFlag=final?3:2;
        WaitFlag<HardEvent::MTE1_M>(t);
        if(first) {
            WaitFlag<HardEvent::FIX_M>(0);
            Mmad(cz,la,lb,mm);
        } else {
            mm.cmatrixInitVal=false;
            Mmad(cz,la,lb,cz,mm);
        }
        SetFlag<HardEvent::M_MTE1>(t+3);
    }
    template<int D,int Slots,bool NZ>
    __aicore__ inline void cycle(int af,int bf,int co,int an,int bn,bool more,bool first) {
        static_assert(Slots*D==8*TK && D%(2*TK)==0,"even depth");
        if(first) {
#pragma unroll
            for(int p=0;p<Slots-1;p++) issue<D,NZ>(p,af,bf,p*D);
        }
        for(int begin=0;begin<E;begin+=Slots*D) {
#pragma unroll
            for(int s=0;s<Slots;s++) {
                const int next=(s+Slots-1)&(Slots-1);
                int future=begin+(s+Slots-1)*D;
                if(future<E) issue<D,NZ>(next,af,bf,future);
                else if(more) issue<D,NZ>(next,an,bn,future-E);
                WaitFlag<HardEvent::MTE2_MTE1>(s);
#pragma unroll
                for(int off=0;off<D;off+=TK) {
                    bool init=begin==0 && s==0 && off==0;
                    bool last=begin+Slots*D==E && s==Slots-1 && off+TK==D;
                    step<D>(s,off,init,last);
                }
            }
        }
        retire(co);
    }
