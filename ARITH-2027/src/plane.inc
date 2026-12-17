// Only included by ar_ctrl. Here L denotes D, the length per plane.
    __aicore__ inline void planeLoad(int s,int af,int bf,int k,int sa,int sb) {
        WaitFlag<HardEvent::MTE1_MTE2>(s);
        Nd2NzParams ca{1,BM,(uint16_t)L,0,(uint16_t)L,BM,1,1};
        Nd2NzParams cb{1,(uint16_t)L,BN,0,BN,(uint16_t)L,1,1};
        int ia=af+k*BM,ib=bf+k*BN;
        int ak=2*s*BM*L, bk=2*s*BN*L;
        if(layout==4||layout==5) {
            DataCopy(ax[ak],A[ia],BM*L);
            if(sa) DataCopy(ax[ak+BM*L],A[ia+sa],BM*L);
        } else {
            DataCopy(ax[ak],A[ia],ca);
            if(sa) DataCopy(ax[ak+BM*L],A[ia+sa],ca);
        }
        if(layout==4||layout==6) {
            DataCopy(bx[bk],B[ib],BN*L);
            if(sb) DataCopy(bx[bk+BN*L],B[ib+sb],BN*L);
        } else {
            DataCopy(bx[bk],B[ib],cb);
            if(sb) DataCopy(bx[bk+BN*L],B[ib+sb],cb);
        }
        SetFlag<HardEvent::MTE2_MTE1>(s);
    }
    __aicore__ inline void planeTile(int af,int bf,int co,int sa,int sb,int op) {
        int steps=K/L;
        int advance=style==5?min(steps,S-1):1;
        for(int i=0;i<advance;i++) planeLoad(i,af,bf,i*L,sa,sb);
        int saH=sa?BM*L:0, sbH=sb?BN*L:0;
        for(int i=0,k=0;i<steps;i++,k+=L) {
            int s=i%S;
            if(i+advance<steps) planeLoad((i+advance)%S,af,bf,k+advance*L,sa,sb);
            WaitFlag<HardEvent::MTE2_MTE1>(s);
            for(int term=0;term<(op==3?3:2);term++) {
                bool main=(op!=7&&term==(op==3?2:1));
                bool left=!main&&(op==5||term==1);
                int oa=s*BM*L+((left||main)?saH:0);
                int ob=s*BN*L+((!left||main)?sbH:0);
                bool last=term==(op==3?2:1);
                for(int w=0;w<L;w+=TK) {
                    bool release=last&&w+TK==L;
                    inner(s,w,w,(i==0&&term==0&&w==0),release&&i+1==steps,release,-1,-1,oa,ob);
                }
            }
        }
        retire(co);
    }
    __aicore__ inline void control(int batch,int share,int op) {
        int nx=M/BM,ny=N/BN;
        int na=op==5?0:M*K*(share==1?1:batch);
        int nb=op==4?0:N*K*(share==2?1:batch);
        for(int id=GetBlockIdx();id<nx*ny*batch;id+=GetBlockNum()) {
            int af,bf,co;
            point(id,share,0,0,nx,ny,af,bf,co);
            planeTile(af,bf,co,na,nb,op);
        }
    }
