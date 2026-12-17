int independent=0;
    // Physical starts are measured in L panels. narrow starts on an even panel.
    template<bool Narrow>
    __aicore__ inline void preload(int af,int bf,int i) {
        constexpr int factor=Narrow?2:1;
        const int slot=(i/factor)%S,token=slot+(Narrow?S:0);
        const int k=i*L, at=slot*factor*L;
        WaitFlag<HardEvent::MTE1_MTE2>(token);
        if constexpr((BM==128)==Narrow) {
            auto dst=ax[at*BM];
            if(layout==4) DataCopy(dst,A[af+k*BM],BM*L*factor);
            else {
                Nd2NzParams p{1,BM,(uint16_t)(factor*L),0,(uint16_t)E,BM,1,1};
                DataCopy(dst,A[af+k],p);
            }
        } else {
            auto dst=bx[at*BN];
            if(layout==4) DataCopy(dst,B[bf+k*BN],BN*L*factor);
            else {
                Nd2NzParams p{1,(uint16_t)L,BN,0,(uint16_t)N,(uint16_t)L,1,1};
                DataCopy(dst,B[bf+k*N],p);
                if constexpr(Narrow) DataCopy(dst[BN*L],B[bf+(k+L)*N],p);
            }
        }
        SetFlag<HardEvent::MTE2_MTE1>(token);
    }
    __aicore__ inline void dual(int af,int bf,int co,int an,int bn,bool more,bool first) {
        const int count=E/L;
        if(first) {
            for(int j=0;j<S-1;++j) {
                preload<false>(af,bf,j);
                preload<true>(af,bf,2*j);
            }
        }
        for(int i=0;i<count;++i) {
            int l=i+S-1,r=i+2*(S-1);
            int wide=i%S,narrow=S+((i>>1)%S);
            if(independent==1) {
                if(l<count) preload<false>(af,bf,l);
                else if(more) preload<false>(an,bn,l-count);
            }
            if(!(i&1)) {
                if(r<count) preload<true>(af,bf,r);
                else if(more) preload<true>(an,bn,r-count);
            }
            if(independent==2) {
                if(l<count) preload<false>(af,bf,l);
                else if(more) preload<false>(an,bn,l-count);
            }
            WaitFlag<HardEvent::MTE2_MTE1>(wide);
            if(!(i&1)) WaitFlag<HardEvent::MTE2_MTE1>(narrow);
            const int delta=(i%(2*S)-wide)*L;
            for(int w=0;w<L;w+=TK) {
                inner(wide,w,w,i==0&&w==0,i==count-1&&w+TK==L,w+TK==L,-1,-1,
                      BM==128?BM*delta:0,BN==128?BN*delta:0,(i&1)?narrow:-1);
            }
        }
        retire(co);
    }
