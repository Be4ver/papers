bool joined=false;
    // The producer stores two independent batches. The consumer composes them
    // in L1 with one shared operand. Adjacent elements remain aligned to C0.
    __aicore__ inline void pairfetch(int at,int k,bool stay,bool first) {
        const int s=top;
        top=s+1==S?0:s+1;
        const int step=128*E;
        auto xa=ax[((BM==128 && stay)?k:s*L)*BM];
        auto xb=bx[((BN==128 && stay)?k:s*L)*BN];
        WaitFlag<HardEvent::MTE1_MTE2>(s);
        int offa=(BM==128?0:at*step)+(layout?k*128:k);
        int offb=(BN==128?0:at*step)+k*128;
        if (BM==256||!stay||first) {
            Nd2NzParams ca{1,128,(uint16_t)L,0,(uint16_t)(layout?L:E),BM,1,1};
            if(layout==4) {
                if constexpr(BM==256) {
                    DataCopyParams p{(uint16_t)(L/C0),128,0,128};
                    DataCopy(xa,A[offa],p);
                    DataCopy(xa[128*C0],A[offa+step],p);
                } else DataCopy(xa,A[offa],128*L);
            } else if(layout==0) {
                Nd2NzParams big{1,BM,(uint16_t)L,0,(uint16_t)E,BM,1,1};
                DataCopy(xa,A[offa],big);
            } else {
                DataCopy(xa,A[offa],ca);
                if constexpr(BM==256) DataCopy(xa[128*C0],A[offa+step],ca);
            }
        }
        if (BN==256||!stay||first) {
            Nd2NzParams cb{1,(uint16_t)L,128,0,128,(uint16_t)L,1,1};
            if(layout==4) {
                DataCopy(xb,B[offb],128*L);
                if constexpr(BN==256) DataCopy(xb[128*L],B[offb+step],128*L);
            } else {
                DataCopy(xb,B[offb],cb);
                if constexpr(BN==256) DataCopy(xb[128*L],B[offb+step],cb);
            }
        }
        SetFlag<HardEvent::MTE2_MTE1>(s);
    }
    __aicore__ inline void pairbody(int first,int len,int at,bool initial) {
        joined=true;
        const int cores=GetBlockNum();
        reuse=BM==128?1:2;
        const bool stay=style==3;
        int s=top;
        for(int r=0;r<len;++r) {
            const int dst=2*(first+r*cores)*16384;
            const int src=2*(at+r*cores);
            bool headpair=initial&&r==0;
            if(!r) pairfetch(src,0,stay,headpair);
            for(int k=0;k<E;k+=L) {
                if(k+L<E) pairfetch(src,k+L,stay,headpair);
                else if(r+1<len) pairfetch(src+2*cores,0,stay,false);
                WaitFlag<HardEvent::MTE2_MTE1>(s);
                for(int w=0;w<L;w+=TK)
                    inner(s,w,w,k+w==0,k+w+TK==E,w+TK==L,-1,stay?k:-1);
                s=s+1==S?0:s+1;
            }
            if constexpr(BN==256) {
                SetFlag<HardEvent::M_FIX>(2);
                WaitFlag<HardEvent::M_FIX>(2);
                FixpipeParamsV220 p;
                p.mSize=128;p.nSize=128;p.srcStride=128;p.dstStride=128;p.unitFlag=0;
                Fixpipe(C[dst],cz,p);
                Fixpipe(C[dst+16384],cz[16384],p);
                SetFlag<HardEvent::FIX_M>(0);
            } else retire(dst);
        }
    }
