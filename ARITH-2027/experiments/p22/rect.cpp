#include "kernel_operator.h"
using namespace AscendC;
#ifdef __DAV_C220_CUBE__
template<class T>
class Rect22 {
    struct Tile {int row,col,height,width,af,bf;};
    static constexpr int R=sizeof(T), TK=128/R, C0=32/R;
    TBuf<TPosition::A1> a1;TBuf<TPosition::B1> b1;
    TBuf<TPosition::A2> a0;TBuf<TPosition::B2> b0;
    TBuf<TPosition::CO1> c0;
    GlobalTensor<T> A,B;
    GlobalTensor<float> C;
    LocalTensor<T> ax,bx,ay,by;
    LocalTensor<float> cz;
    int M,N,E,BM,BN,L,S,nx,ny,order,sw,layout;
    int micro=0,oldheight=0;
    int rowBase,colBase,extraM,extraN;
    __aicore__ inline Tile point(int j) {
        int u,v;
        if(sw&1) {
            int col=j/(nx*order)*order,rem=j-col*nx,w=min(ny-col,order);
            v=col+rem%w;u=rem/w;
            if((sw&2)&&((col/order)&1))u=nx-1-u;
        } else {
            int row=j/(ny*order)*order,rem=j-row*ny,w=min(nx-row,order);
            u=row+rem%w;v=rem/w;
            if((sw&2)&&((row/order)&1))v=ny-1-v;
        }
        int row=u*rowBase+min(u,extraM)*16,col=v*colBase+min(v,extraN)*16;
        return {row,col,rowBase+(u<extraM?16:0),colBase+(v<extraN?16:0),row*E,layout?col*E:col};
    }
    __aicore__ inline void fetch(const Tile &z,int k,int s) {
        auto a=ax[s*BM*L];auto b=bx[s*BN*L];
        WaitFlag<HardEvent::MTE1_MTE2>(s);
        if(layout) {
            DataCopy(a,A[z.af+k*z.height],z.height*L);
            DataCopy(b,B[z.bf+k*z.width],z.width*L);
        } else {
            Nd2NzParams p{1,(uint16_t)z.height,(uint16_t)L,0,(uint16_t)E,(uint16_t)z.height,1,1};
            Nd2NzParams q{1,(uint16_t)L,(uint16_t)z.width,0,(uint16_t)N,(uint16_t)L,1,1};
            DataCopy(a,A[z.af+k],p);DataCopy(b,B[z.bf+k*N],q);
        }
        SetFlag<HardEvent::MTE2_MTE1>(s);
    }
    __aicore__ inline void product(const Tile &z,int k,int w,int s) {
        const int t=micro;micro=1-t;
        auto la=ay[t*(32768/R)];auto lb=by[t*(32768/R)];
        LoadData3DParamsV2Pro pa;
        pa.channelSize=TK;pa.extConfig=(uint64_t(z.height)<<16)|TK;
        LoadData3DParamsV2Pro pb;
        pb.channelSize=z.width;pb.extConfig=(uint64_t(TK)<<16)|z.width;pb.fMatrixCtrl=true;
        WaitFlag<HardEvent::M_MTE1>(t+3);
        LoadData<T>(lb,bx[s*BN*L+w*C0],pb);
        LoadData<T>(la,ax[s*BM*L+w*z.height],pa);
        if(w+TK==L)SetFlag<HardEvent::MTE1_MTE2>(s);
        SetFlag<HardEvent::MTE1_M>(t);
        MmadParams mm;
        mm.m=z.height;mm.n=z.width;mm.k=TK;mm.unitFlag=k+w+TK==E?3:2;
        WaitFlag<HardEvent::MTE1_M>(t);
        if(k+w==0) {
            WaitFlag<HardEvent::FIX_M>(0);
            Mmad(cz,la,lb,mm);
        } else {
            mm.cmatrixInitVal=false;
            Mmad(cz,la,lb,cz,mm);
        }
        SetFlag<HardEvent::M_MTE1>(t+3);
    }
    __aicore__ inline void finishTile(const Tile &z) {
        FixpipeParamsV220 p;
        p.mSize=z.height;p.nSize=z.width;p.srcStride=z.height;p.dstStride=N;p.unitFlag=3;
        Fixpipe(C[z.row*N+z.col],cz,p);
        SetFlag<HardEvent::FIX_M>(0);
    }
public:
    __aicore__ inline void run(TPipe &pipe,GM_ADDR x,GM_ADDR y,GM_ADDR z,int m,int n,int e,
                             int bm,int bn,int lay,int depth,int stages,int g,int path) {
        SetHF32Mode(false);
        M=m;N=n;E=e;BM=bm;BN=bn;layout=lay;L=depth;S=stages;order=g;sw=path;
        nx=(M+BM-1)/BM;ny=(N+BN-1)/BN;
        // Each group receives at least 128 entries on these 128-aligned inputs.
        rowBase=M/(16*nx)*16;colBase=N/(16*ny)*16;
        extraM=(M-nx*rowBase)/16;extraN=(N-ny*colBase)/16;
        int first=GetBlockIdx(),total=nx*ny,count=GetBlockNum();
        A.SetGlobalBuffer((__gm__ T*)x);B.SetGlobalBuffer((__gm__ T*)y);
        C.SetGlobalBuffer((__gm__ float*)z);
        pipe.InitBuffer(a1,262144);pipe.InitBuffer(b1,262144);
        pipe.InitBuffer(a0,65536);pipe.InitBuffer(b0,65536);pipe.InitBuffer(c0,131072);
        ax=a1.template Get<T>();bx=b1.template Get<T>();
        ay=a0.template Get<T>();by=b0.template Get<T>();cz=c0.Get<float>();
        static constexpr uint8_t pad[4]{};
        Load3DSetFMatrixBCal(1,L,pad);
        for(int i=0;i<S;i++)SetFlag<HardEvent::MTE1_MTE2>(i);
        for(int i=0;i<2;i++)SetFlag<HardEvent::M_MTE1>(i+3);
        SetFlag<HardEvent::FIX_M>(0);
        if(first<total) {
            Tile cur=point(first);
            for(int s=0;s<S-1;s++)fetch(cur,s*L,s);
            for(int id=first;id<total;id+=count) {
                Tile next=cur;
                bool more=id+count<total;
                if(more)next=point(id+count);
                if(cur.height!=oldheight) {
                    PipeBarrier<PIPE_MTE1>();
                    Load3DSetFMatrixCal(1,cur.height,pad);
                    oldheight=cur.height;
                }
                int s=0,t=S-1;
                for(int k=0;k<E;k+=L) {
                    int nextk=k+(S-1)*L;
                    if(nextk<E)fetch(cur,nextk,t);
                    else if(more)fetch(next,nextk-E,t);
                    WaitFlag<HardEvent::MTE2_MTE1>(s);
                    for(int w=0;w<L;w+=TK)product(cur,k,w,s);
                    s=(s+1==S?0:s+1);t=(t+1==S?0:t+1);
                }
                finishTile(cur);
                cur=next;
            }
        }
        for(int i=0;i<S;i++)WaitFlag<HardEvent::MTE1_MTE2>(i);
        for(int i=0;i<2;i++)WaitFlag<HardEvent::M_MTE1>(i+3);
        WaitFlag<HardEvent::FIX_M>(0);
    }
};
#endif
extern "C" __global__ __aicore__ void ar_rect(GM_ADDR x,GM_ADDR y,GM_ADDR z,
        int m,int n,int k,int mode,int bm,int bn,int lay,int depth,int stages,int g,int sw) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIC_ONLY);
#ifdef __DAV_C220_CUBE__
    TPipe pipe;
    int e=mode==2?2*k:k;
    if(mode==0) {
        Rect22<float> core;core.run(pipe,x,y,z,m,n,e,bm,bn,lay,depth,stages,g,sw);
    } else {
        Rect22<half> core;core.run(pipe,x,y,z,m,n,e,bm,bn,lay,depth,stages,g,sw);
    }
#endif
}
