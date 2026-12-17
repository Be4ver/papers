#pragma once
// 910B3 aligned GEMM. Dual consumers share the small A or B operand across a
// 128 x 256 or 256 x 128 output. Independent release tokens for L1, L0, L0C.
template<class T, int BM, int BN>
class StreamGemm {
    static constexpr int R=sizeof(T);
    static constexpr int C0=32/R;
    static constexpr int TK=32768/R/(BM>BN?BM:BN);
    static constexpr int CS=BM*BN<=16384?2:1;
    static constexpr int AL=262144;
    static constexpr int BL=524288-AL;
    TBuf<TPosition::A1> a1;
    TBuf<TPosition::B1> b1;
    TBuf<TPosition::A2> a0;
    TBuf<TPosition::B2> b0;
    TBuf<TPosition::CO1> c0;
    GlobalTensor<T> A,B;
    GlobalTensor<float> C;
    int M,N,K,E,L,S,layout,order,sw,alg;
    // TPipe reserves and primes M_MTE1 0, 1, 2 on C220. Our IDs are 3 and 4.
    int style=0;
    int reuse=0;
    int top=0,micro=0,head=0;
    LocalTensor<T> ax,bx,ay,by;
    LocalTensor<float> cz;

    __aicore__ inline void fetch(int af,int bf,int k,bool resident=false,bool first=false) {
        int s=top;
        top=(s+1==S?0:s+1);
        auto xa=ax[(resident&&reuse==1?k:s*L)*BM];
        auto xb=bx[(resident&&reuse==2?k:s*L)*BN];
        WaitFlag<HardEvent::MTE1_MTE2>(s);
        bool ta=layout==1||layout>=3;
        bool tb=layout==1||layout==2||layout>=4;
        Nd2NzParams ca{1,BM,(uint16_t)L,0,(uint16_t)(ta?L:E),BM,1,1};
        Nd2NzParams cb{1,(uint16_t)L,BN,0,(uint16_t)(tb?BN:N),(uint16_t)L,1,1};
        if(style>=8) {
            if(layout==4||layout==6) DataCopy(xb,B[bf+k*BN],BN*L);
            else DataCopy(xb,B[bf+(tb?k*BN:k*N)],cb);
        }
        if(!resident||reuse!=1||first) {
            if(layout==4||layout==5) DataCopy(xa,A[af+k*BM],BM*L);
            else DataCopy(xa,A[af+(ta?k*BM:k)],ca);
        }
        if(style<8&&(!resident||reuse!=2||first)) {
            if(layout==4||layout==6) DataCopy(xb,B[bf+k*BN],BN*L);
            else DataCopy(xb,B[bf+(tb?k*BN:k*N)],cb);
        }
        SetFlag<HardEvent::MTE2_MTE1>(s);
    }

    // Same 512 KiB total. With a 128x256 tile, load A once for two
    // successive B blocks. With 256x128 reuse the longer B panel.
    __aicore__ inline void ahead(int af,int bf,int k,int it) {
        int s=it&1;
        int duo=(it/2)&1;
        const bool even=(s==0);
        WaitFlag<HardEvent::MTE1_MTE2>(s);
        if(even) WaitFlag<HardEvent::MTE1_MTE2>(duo+2);
        if(BM==256||even) {
            int d=BM==128?2*L:L;
            int slot=BM==128?duo:s;
            Nd2NzParams ca{1,BM,(uint16_t)d,0,(uint16_t)E,BM,1,1};
            DataCopy(ax[slot*(BM*d)],A[af+k],ca);
        }
        if(BN==256||even) {
            int d=BN==128?2*L:L;
            int slot=BN==128?duo:s;
            Nd2NzParams cb{1,(uint16_t)d,BN,0,(uint16_t)N,(uint16_t)d,1,1};
            DataCopy(bx[slot*(BN*d)],B[bf+k*N],cb);
        }
        SetFlag<HardEvent::MTE2_MTE1>(s);
    }
    __aicore__ inline void inner(int s,int xk,int yk,bool init,bool end,bool release,int it=-1,int residentK=-1,int oa=0,int ob=0) {
        int t=micro;
        micro=1-t;
        // One hardware half-buffer per parity even for the narrower operand.
        auto la=ay[t*(32768/R)];
        auto lb=by[t*(32768/R)];
        LoadData3DParamsV2Pro pa;
        pa.channelSize=TK;
        pa.extConfig=(uint64_t(BM)<<16)|TK;
        LoadData3DParamsV2Pro pb;
        pb.channelSize=BN;
        pb.extConfig=(uint64_t(TK)<<16)|BN;
        pb.fMatrixCtrl=true;
        WaitFlag<HardEvent::M_MTE1>(t+3);
        int bidx=it>=0&&BN==128?((it&2)*BN*L+(s*L+yk)*C0):s*(BN*L)+yk*C0;
        int aidx=it>=0&&BM==128?((it&3)*L+xk)*BM:s*(BM*L)+xk*BM;
        if(residentK>=0) {
            if(reuse==2) bidx=residentK*BN+yk*C0;
            if(reuse==1) aidx=(residentK+xk)*BM;
        }
        LoadData<T>(lb,bx[bidx+ob],pb);
        LoadData<T>(la,ax[aidx+oa],pa);
        if(release) {
            SetFlag<HardEvent::MTE1_MTE2>(s);
            if(it>=0 && s==1) SetFlag<HardEvent::MTE1_MTE2>(2+((it/2)&1));
        }
        SetFlag<HardEvent::MTE1_M>(t);
        auto z=cz[head*BM*BN];
        MmadParams mm;
        mm.m=BM; mm.n=BN; mm.k=TK; mm.unitFlag=end?3:2;
        WaitFlag<HardEvent::MTE1_M>(t);
        if(init) {
            WaitFlag<HardEvent::FIX_M>(head);
            Mmad(z,la,lb,mm);
        } else {
            mm.cmatrixInitVal=false;
            Mmad(z,la,lb,z,mm);
        }
        SetFlag<HardEvent::M_MTE1>(t+3);
    }

    __aicore__ inline void retire(int co) {
        FixpipeParamsV220 p;
        p.mSize=BM; p.nSize=BN; p.srcStride=BM; p.dstStride=N; p.unitFlag=3;
        Fixpipe(C[co],cz[head*(BM*BN)],p);
        SetFlag<HardEvent::FIX_M>(head);
        if constexpr(CS==2) head=1-head;
    }
    // For long panels, issue S-1 requests before beginning the first tile.
    // During the last panel(s), read the head of the following tile.
    __aicore__ inline void piped(int af,int bf,int co,int an,int bn,bool more,bool first) {
        int advance=(style==5||style==8)?S-1:1;
        int s=top;
        if(first) {
            for(int i=0;i<advance;i++) fetch(af,bf,i*L,(style==3||style==6||style==7),true);
        } else {
            s=(s+S-advance)%S;
        }
        for(int k=0;k<E;k+=L) {
            int future=k+advance*L;
            if(future<E) fetch(af,bf,future,(style==3||style==6||style==7),first);
            else if(more) fetch(an,bn,future-E,(style==3||style==6||style==7),false);
            WaitFlag<HardEvent::MTE2_MTE1>(s);
            if((style==3||style==6||style==7)) {
                for(int w=0;w<L;w+=TK)
                    inner(s,w,w,k+w==0,k+w+TK==E,w+TK==L,-1,k);
            } else if(style==4) {
                for(int w=0;w<L;w+=2*TK) {
                    inner(s,w,w,k+w==0,false,false);
                    inner(s,w+TK,w+TK,false,k+w+2*TK==E,w+2*TK==L);
                }
            } else {
                for(int w=0;w<L;w+=TK)
                    inner(s,w,w,k+w==0,k+w+TK==E,w+TK==L);
            }
            s=s+1==S?0:s+1;
        }
        retire(co);
    }
    __aicore__ inline void tile(int af,int bf,int co) {
        if(style==1) {
            ahead(af,bf,0,0);
            for(int k=0,it=0;k<E;k+=L,it++) {
                if(k+L<E) ahead(af,bf,k+L,it+1);
                WaitFlag<HardEvent::MTE2_MTE1>(it&1);
                for(int w=0;w<L;w+=TK)
                    inner(it&1,w,w,k+w==0,k+w+TK==E,w+TK==L,it);
            }
        } else {
        int s=top;
        fetch(af,bf,0);
        for(int k=0;k<E;k+=L) {
            if(k+L<E) fetch(af,bf,k+L);
            WaitFlag<HardEvent::MTE2_MTE1>(s);
            for(int w=0;w<L;w+=TK)
                inner(s,w,w,k+w==0,k+w+TK==E,w+TK==L);
            s=(s+1==S?0:s+1);
        }
        }
        retire(co);
    }
public:
    __aicore__ inline void init(TPipe &pipe,GM_ADDR a,GM_ADDR b,GM_ADDR c,int m,int n,int k,
                               int mode,int lay,int depth,int stages,int g,int path) {
        M=m;N=n;K=k;alg=mode;E=mode>=2?2*k:k;layout=lay;L=depth;S=stages;order=g;sw=path%4;style=path/4;
        A.SetGlobalBuffer((__gm__ T*)a);
        B.SetGlobalBuffer((__gm__ T*)b);
        C.SetGlobalBuffer((__gm__ float*)c);
        pipe.InitBuffer(a1,AL);pipe.InitBuffer(b1,BL);
        pipe.InitBuffer(a0,65536);pipe.InitBuffer(b0,65536);
        pipe.InitBuffer(c0,131072);
        SetHF32Mode(false);
        ax=a1.template Get<T>();bx=b1.template Get<T>();
        ay=a0.template Get<T>();by=b0.template Get<T>();
        cz=c0.Get<float>();
        static constexpr uint8_t pad[4]{};
        Load3DSetFMatrixCal(1,BM,pad);
        Load3DSetFMatrixBCal(1,style==1&&BN==128?2*L:L,pad);
        for(int i=0;i<(style==1?4:S);i++) SetFlag<HardEvent::MTE1_MTE2>(i);
        for(int i=0;i<2;i++) SetFlag<HardEvent::M_MTE1>(i+3);
        for(int i=0;i<CS;i++) SetFlag<HardEvent::FIX_M>(i);
    }
    __aicore__ inline void point(int id,int share,int r0,int c0_,int nx,int ny,int &af,int &bf,int &co) {
        const int tiles=nx*ny;
        int g=id/tiles,h=id%tiles;
        int u,v;
        if(sw&1) {
            int col=h/(nx*order)*order,rem=h-col*nx,w=min(ny-col,order);
            v=col+rem%w;u=rem/w;
            if((sw&2)&&((col/order)&1)) u=nx-1-u;
        } else {
            int row=h/(ny*order)*order,rem=h-row*ny,w=min(nx-row,order);
            u=row+rem%w;v=rem/w;
            if((sw&2)&&((row/order)&1)) v=ny-1-v;
        }
        int r=r0+u*BM,c=c0_+v*BN;
        af=((share==1?0:g*M)+r)*E;
        bf=(share==2?0:g*N*E)+((layout==1||layout==2||layout>=4)?c*E:c);
        co=(g*M+r)*N+c;
    }
    __aicore__ inline void run(int batch,int share,int r0,int rows,int col0=0,int cols=0) {
        const int nx=rows/BM,ny=(cols==0?N:cols)/BN,tiles=nx*ny;
        const int count=GetBlockNum(),end=tiles*batch,base=GetBlockIdx();
        reuse=share;
        if(base>=end) return;
        if(style==6||style==7) {
            const bool left=style==6;
            reuse=left?1:2;
            int nr=left?nx:nx/order, nc=left?ny/order:ny;
            int astride=BM*E;
            int bstride=BN*((layout==1||layout==2||layout>=4)?E:1);
            for(int id=base;id<nr*nc;id+=count) {
                int u=sw&1?id/nc:id%nr;
                int v=sw&1?id%nc:id/nr;
                if((sw&2)&&(u&1)) v=nc-1-v;
                u=left?u:u*order;
                v=left?v*order:v;
                int a=u*astride,b=v*bstride;
                int c=u*BM*N+v*BN;
                int da=left?0:astride,db=left?bstride:0,dc=left?BN:BM*N;
                for(int j=0;j<order;j++) {
                    piped(a,b,c,a+da,b+db,j+1<order,j==0);
                    a+=da;b+=db;c+=dc;
                }
                // The stationary panel may be read from a different slot than
                // the rolling panel. Return the complete panel before reuse.
                if(id+count<nr*nc) {
                    SetFlag<HardEvent::MTE1_MTE2>(4);
                    WaitFlag<HardEvent::MTE1_MTE2>(4);
                }
            }
        } else if(style>=2) {
            int af,bf,co;
            point(base,share,r0,col0,nx,ny,af,bf,co);
            for(int id=base;id<end;id+=count) {
                int an=0,bn=0,cn=0;
                bool more=id+count<end;
                if(more) point(id+count,share,r0,col0,nx,ny,an,bn,cn);
                piped(af,bf,co,an,bn,more,id==base);
                af=an;bf=bn;co=cn;
            }
        } else {
            for(int id=base;id<end;id+=count) {
                int af,bf,co;
                point(id,share,r0,col0,nx,ny,af,bf,co);
                tile(af,bf,co);
            }
        }
    }
#ifdef AR_CONTROLS
#include "plane.inc"
#endif
    __aicore__ inline void finish() {
        for(int i=0;i<(style==1?4:S);i++) WaitFlag<HardEvent::MTE1_MTE2>(i);
        for(int i=0;i<2;i++) WaitFlag<HardEvent::M_MTE1>(i+3);
        for(int i=0;i<CS;i++) WaitFlag<HardEvent::FIX_M>(i);
    }
};
