// P21. On each lane, a short band of the narrow operand can remain in L1
// across q complete outputs. The wide side always follows the same ring.
    int win21=0,pin21=0,span21=0,first21=0;

    __aicore__ inline int slot21(int i,int s) {
        if (i>=first21 && i<first21+span21) return S+i-first21;
        return s;
    }
    __aicore__ inline void fetch21(int af,int bf,int i,int s,bool repeat) {
        int t=slot21(i,s);
        bool skip=repeat && t>=S;
        int k=i*L;
        WaitFlag<HardEvent::MTE1_MTE2>(s);
        if(BM==256||!skip) {
            auto xa=ax[(BM==256?s:t)*(L*BM)];
            if(layout==4) DataCopy(xa,A[af+k*BM],BM*L);
            else {
                Nd2NzParams ca{1,BM,(uint16_t)L,0,(uint16_t)E,BM,1,1};
                DataCopy(xa,A[af+k],ca);
            }
        }
        if(BN==256||!skip) {
            auto xb=bx[(BN==256?s:t)*(L*BN)];
            if(layout==4) DataCopy(xb,B[bf+k*BN],BN*L);
            else {
                Nd2NzParams cb{1,(uint16_t)L,BN,0,(uint16_t)N,(uint16_t)L,1,1};
                DataCopy(xb,B[bf+k*N],cb);
            }
        }
        SetFlag<HardEvent::MTE2_MTE1>(s);
    }
    __aicore__ inline void point21(int j,int nx,int ny,int &af,int &bf,int &co) {
        // nx wide groups, ny narrow positions. Each consecutive group of q
        // outputs changes only the wide index.
        int h=j/win21,z=j%win21,u,v;
        if(sw&1) {
            int col=h/(nx*order)*order,rem=h-col*nx,w=min(ny-col,order);
            v=col+rem%w;u=rem/w;
            if((sw&2)&&((col/order)&1)) u=nx-1-u;
        } else {
            int row=h/(ny*order)*order,rem=h-row*ny,w=min(nx-row,order);
            u=row+rem%w;v=rem/w;
            if((sw&2)&&((row/order)&1)) v=ny-1-v;
        }
        u=u*win21+z;
        int r=(BM==256?u:v)*BM;
        int c=(BN==256?u:v)*BN;
        af=r*E;
        bf=layout==4?c*E:c;
        co=r*N+c;
    }
    __aicore__ inline int item21(int i,int full,int count,int core) {
        if(i<full) return ((i/win21)*count+core)*win21+i%win21;
        return i*count+core;
    }
    __aicore__ inline void run21() {
        int count=GetBlockNum(),core=GetBlockIdx();
        const int nx=(BM==256?M:N)/(256*win21),ny=(BM==128?M:N)/128;
        const int tiles=nx*ny*win21;
        int full=tiles/(count*win21)*win21;
        if(core>=tiles) return;
        int limit=(tiles+count-1-core)/count;
        const int D=E/L;
        int spare=(524288-384*L*R*S)/(128*L*R);
        span21=pin21?min(D,spare):0;
        first21=pin21==2?D-span21:0;
        int af,bf,co;
        point21(item21(0,full,count,core),nx,ny,af,bf,co);
        for(int s=0;s<S-1;s++) fetch21(af,bf,s,s,false);
        for(int out=0;out<limit;out++) {
            int an=0,bn=0,cn=0;
            bool more=out+1<limit;
            if(more) point21(item21(out+1,full,count,core),nx,ny,an,bn,cn);
            bool same=out<full && out%win21!=0;
            bool next=out+1<full && (out+1)%win21!=0;
            int s=0,r=S-1;
            for(int i=0;i<D;i++) {
                int future=i+S-1;
                if(future<D) fetch21(af,bf,future,r,same);
                else if(more) fetch21(an,bn,future-D,r,next);
                WaitFlag<HardEvent::MTE2_MTE1>(s);
                int offset=(slot21(i,s)-s)*L*128;
                for(int w=0;w<L;w+=TK) {
                    inner(s,w,w,i==0&&w==0,i+1==D&&w+TK==L,w+TK==L,
                          -1,-1,BM==128?offset:0,BN==128?offset:0);
                }
                s=(s+1==S?0:s+1);
                r=(r+1==S?0:r+1);
            }
            retire(co);
            af=an;bf=bn;co=cn;
        }
    }
