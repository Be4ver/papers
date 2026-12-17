#pragma once

template<class T>
class TileGemm {
    TQue<TPosition::A1,2> qa;
    TQue<TPosition::B1,2> qb;
    TQue<TPosition::A2,2> za;
    TQue<TPosition::B2,2> zb;
    TBuf<TPosition::CO1> cc;
    GlobalTensor<T> A,B;
    GlobalTensor<float> C;
    int head=0;
    bool packed=false;
    int M,N,K,alen,blen,mode;
    static constexpr int c0=32/sizeof(T);

    __aicore__ inline void load(int i,int j,int k,int m,int n,int d) {
        const bool dual=mode>=2;
        const int span=dual?2*d:d;
        auto x=qa.template AllocTensor<T>();
        auto y=qb.template AllocTensor<T>();
        if(packed) {
            Nd2NzParams copy{1,(uint16_t)span,128,0,128,(uint16_t)span,1,1};
            DataCopy(x,A[(i+k*128)*(dual?2:1)],copy);
            qa.EnQue(x);
            DataCopy(y,B[(j*K+k*128)*(dual?2:1)],copy);
            qb.EnQue(y);
            return;
        }
        Nd2NzParams ap{1,(uint16_t)m,(uint16_t)d,0,(uint16_t)K,(uint16_t)m,1,1};
        Nd2NzParams bp{1,(uint16_t)d,(uint16_t)n,0,(uint16_t)N,(uint16_t)span,1,1};
        DataCopy(x,A[i+k],ap);
        if(dual) DataCopy(x[d*m],A[alen+i+k],ap);
        qa.EnQue(x);
        DataCopy(y,B[j+k*N],bp);
        if(dual) DataCopy(y[d*c0],B[blen+j+k*N],bp);
        qb.EnQue(y);
    }

    __aicore__ inline void step(LocalTensor<T> x,LocalTensor<T> y,int m,int n,int t,
                              int ia,int ib,bool first,bool last,int span=0) {
        auto a=za.template AllocTensor<T>();
        auto b=zb.template AllocTensor<T>();
        LoadData3DParamsV2Pro pa;
        pa.channelSize=t;
        pa.extConfig=(uint64_t(m)<<16)|uint64_t(t);
        LoadData3DParamsV2Pro pb;
        pb.channelSize=n;
        pb.extConfig=(uint64_t(t)<<16)|uint64_t(n);
        pb.fMatrixCtrl=true;
        LoadData<T>(b,y[ib*c0],pb);
        int pos=packed?((ia/128)*128*c0+(ia%128)*span):ia*m;
        LoadData<T>(a,x[pos],pa);
        zb.EnQue(b);
        za.EnQue(a);
        a=za.template DeQue<T>();
        b=zb.template DeQue<T>();
        auto z=cc.Get<float>()[head];
        MmadParams p;
        p.m=m; p.n=n; p.k=t;
        p.unitFlag=last?3:2;
        if(first) Mmad(z,a,b,p);
        else {
            p.cmatrixInitVal=false;
            Mmad(z,a,b,z,p);
        }
        // Short MMADs revisit L0C before the previous reduction has retired.
        if(m*n<2560) PipeBarrier<PIPE_M>();
        za.FreeTensor(a);
        zb.FreeTensor(b);
    }

    __aicore__ inline void tile(int i,int j,int c,int m,int n,int group) {
        const int depth=min(group, (int)(131072/sizeof(T)/128)/(mode>=2?2:1));
        const int stepK=32768/sizeof(T)/128;
        static constexpr uint8_t pad[4]{};
        Load3DSetFMatrixCal(1,m,pad);
        load(i,j,0,m,n,min(K,depth));
        for(int k=0;k<K;k+=depth) {
            int d=min(K-k,depth);
            if(k+depth<K) load(i,j,k+depth,m,n,min(K-k-depth,depth));
            const int span=mode>=2?2*d:d;
            Load3DSetFMatrixBCal(1,span,pad);
            auto x=qa.template DeQue<T>();
            auto y=qb.template DeQue<T>();
            if(packed) {
                Load3DSetFMatrixCal(1,span,pad);
                const int jump=mode>=2?256:128;
                for(int q=0;q<span;q+=jump) {
                    if(mode==3) {
                        step(x,y,m,n,128,q+128,q,k+q==0,false,span);
                        step(x,y,m,n,128,q,q+128,false,false,span);
                    }
                    if(mode==2) step(x,y,m,n,128,q+128,q+128,k+q==0,false,span);
                    step(x,y,m,n,stepK,q,q,k+q==0&&mode<2,k+d==K&&q+jump==span&&stepK==128,span);
                    if constexpr(sizeof(T)==4)
                        step(x,y,m,n,64,q+64,q+64,false,k+d==K&&q+jump==span,span);
                }
                qa.FreeTensor(x);
                qb.FreeTensor(y);
                continue;
            }
            if(mode==3) {
                for(int q=0;q<d;q+=stepK) {
                    int t=min(stepK,d-q);
                    step(x,y,m,n,t,q+d,q,k+q==0,false);
                    step(x,y,m,n,t,q,q+d,false,false);
                }
            }
            if(mode==2) {
                for(int q=0;q<d;q+=stepK)
                    step(x,y,m,n,min(stepK,d-q),q+d,q+d,k+q==0,false);
            }
            const int last=mode==4?2*d:d;
            for(int q=0;q<last;q+=stepK) {
                int t=min(stepK,last-q);
                step(x,y,m,n,t,q,q,k+q==0&&mode!=2&&mode!=3,k+d==K&&q+t==last);
            }
            qa.FreeTensor(x);
            qb.FreeTensor(y);
        }
        FixpipeParamsV220 p;
        p.mSize=m; p.nSize=n; p.srcStride=m; p.dstStride=N; p.unitFlag=3;
        Fixpipe(C[c],cc.Get<float>()[head],p);
        head^=16384;
    }
public:
    __aicore__ inline void init(TPipe &pipe,GM_ADDR a,GM_ADDR b,GM_ADDR c,
                               int m,int n,int k,int na,int nb,int alg) {
        M=m; N=n; K=k; alen=na; blen=nb; mode=alg;
        A.SetGlobalBuffer((__gm__ T*)a);
        B.SetGlobalBuffer((__gm__ T*)b);
        C.SetGlobalBuffer((__gm__ float*)c);
        pipe.InitBuffer(qa,2,131072);
        pipe.InitBuffer(qb,2,131072);
        pipe.InitBuffer(za,2,32768);
        pipe.InitBuffer(zb,2,32768);
        pipe.InitBuffer(cc,131072);
        SetHF32Mode(false);
    }
    // Full K passes: Al*Bh, then Ah*Bl, then Ah*Bh. Keep L0C live.
    __aicore__ inline void strict(int group) {
        static constexpr uint8_t pad[4]{};
        Load3DSetFMatrixCal(1,128,pad);
        Load3DSetFMatrixBCal(1,group,pad);
        for(int id=GetBlockIdx();id<M/128*(N/128);id+=GetBlockNum()) {
            int r=id/(N/128)*128,s=id%(N/128)*128;
            load(r*K+alen,s,0,128,128,group);
            for(int t=0;t<3*K;t+=group) {
                int next=t+group;
                if(next<3*K) {
                    int aoff=next<K?alen:0;
                    int boff=next>=K && next<2*K?blen:0;
                    load(r*K+aoff,s+boff,next%K,128,128,group);
                }
                auto x=qa.template DeQue<T>();
                auto y=qb.template DeQue<T>();
                for(int i=0;i<group;i+=128)
                    step(x,y,128,128,128,i,i,t+i==0,t+i+128==3*K);
                qa.FreeTensor(x);
                qb.FreeTensor(y);
            }
            FixpipeParamsV220 p;
            p.mSize=128;p.nSize=128;p.srcStride=128;p.dstStride=N;p.unitFlag=3;
            Fixpipe(C[r*N+s],cc.Get<float>()[head],p);
            head^=16384;
        }
    }
    __aicore__ inline void run(int r0,int rows,int batch,int share,int tm,int tn,int group,int order) {
        packed=order>=100;
        if(packed) order-=100;
        int nx=(rows+tm-1)/tm,ny=(N+tn-1)/tn;
        int tiles=nx*ny;
        for(int id=GetBlockIdx();id<tiles*batch;id+=GetBlockNum()) {
            int g=id/tiles,h=id%tiles;
            int u=h/ny,v=h%ny;
            if(order==1){u=h%nx;v=h/nx;}
            if(order>=2) {
                int row=h/(ny*order)*order;
                int rem=h-row*ny,w=min(nx-row,order);
                u=row+rem%w; v=rem/w;
            }
            int r=r0+u*tm,s=v*tn;
            tile(((share==1?0:g*M)+r)*K,(share==2?0:g*K*N)+s,
                 (g*M+r)*N+s,min(tm,r0+rows-r),min(tn,N-s),group);
        }
    }
};
