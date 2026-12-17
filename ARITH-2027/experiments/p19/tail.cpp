#include "kernel_operator.h"
using namespace AscendC;
#ifdef __DAV_C220_CUBE__
#define AR_CONTROLS
#define AR_TAIL
#include "stream.hpp"
#endif
#ifdef __DAV_C220_VEC__
__aicore__ inline void merge19(TPipe &pipe,GM_ADDR ring,GM_ADDR z,GM_ADDR tab,
              int op,int m,int n,int bm,int bn,int group,int sw,int slots,int chunk,
              float scale,bool trace,uint64_t &wait) {
    TQue<TPosition::VECIN,2> a,b;
    TQue<TPosition::VECOUT,2> c;
    pipe.InitBuffer(a,2,chunk*4);pipe.InitBuffer(b,2,chunk*4);pipe.InitBuffer(c,2,chunk*4);
    GlobalTensor<float> src,dst;
    src.SetGlobalBuffer((__gm__ float*)ring);
    dst.SetGlobalBuffer((__gm__ float*)z);
    float sx=1.f,sy=1.f;
    if(tab) {
        GlobalTensor<float> factors;
        factors.SetGlobalBuffer((__gm__ float*)tab);
        sx=factors.GetValue(642);
        sy=factors.GetValue(643);
    }
    const int cols=n/bn,rows=m/bm,g=GetBlockIdx()>>1,lane=GetBlockIdx()&1;
    const int area=bm*bn,cores=GetBlockNum();
    const int strip=chunk/bn;
    DataCopyParams cp{(uint16_t)strip,(uint16_t)(bn/8),0,(uint16_t)((n-bn)/8)};
    for(int i=0,t=g;t<rows*cols;t+=cores,i++) {
        const int j=i%slots,po=(g*slots+j)*2*area+lane*(area/2);
        int r0,c0;
        if(sw&1) {
            const int start=t/(rows*group)*group,rem=t-start*rows,w=min(cols-start,group);
            c0=start+rem%w; r0=rem/w;
            if((sw&2)&&((start/group)&1))r0=rows-1-r0;
        } else {
            const int start=t/(cols*group)*group,rem=t-start*cols,w=min(rows-start,group);
            r0=start+rem%w;c0=rem/w;
            if((sw&2)&&((start/group)&1))c0=cols-1-c0;
        }
        const int co=(r0*bm+lane*(bm/2))*n+c0*bn;
        uint64_t before=0;
        if(trace)before=GetSystemCycle();
        CrossCoreWaitFlag(3+j);
        if(trace)wait+=GetSystemCycle()-before;
        for(int h=0;h<bm/2;h+=strip) {
            auto u=a.AllocTensor<float>();auto v=b.AllocTensor<float>();
            DataCopy(u,src[po+area+h*bn],chunk);
            DataCopy(v,src[po+h*bn],chunk);
            a.EnQue(u);b.EnQue(v);
            u=a.DeQue<float>();v=b.DeQue<float>();
            auto w=c.AllocTensor<float>();
            if(op==6) {
                Muls(u,u,63.f,chunk);
                PipeBarrier<PIPE_V>();
                Add(w,u,v,chunk);
                PipeBarrier<PIPE_V>();
                Muls(w,w,1.f/64.f,chunk);
            } else {
                Muls(v,v,scale,chunk);
                PipeBarrier<PIPE_V>();
                Add(w,u,v,chunk);
            }
            if(tab) {
                PipeBarrier<PIPE_V>();
                Muls(w,w,sx,chunk);
                if(sy!=1.f) {
                    PipeBarrier<PIPE_V>();
                    Muls(w,w,sy,chunk);
                }
            }
            a.FreeTensor(u);b.FreeTensor(v);
            c.EnQue(w);w=c.DeQue<float>();
            DataCopy(dst[co+h*n],w,cp);
            c.FreeTensor(w);
        }
        CrossCoreSetFlag<2,PIPE_MTE3>(8+j);
    }
}
#endif
extern "C" __global__ __aicore__ void ar_tail(GM_ADDR a,GM_ADDR b,GM_ADDR z,GM_ADDR ring,GM_ADDR tab,
        int m,int n,int k,int op,int bm,int bn,int depth,int stages,int group,int path,
        int slots,int chunk,float scale,GM_ADDR trace) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_MIX_AIC_1_2);
    TPipe pipe;
    uint64_t begin=0,wait=0,drain=0;
    int id=GetBlockIdx(),g=id,cores=GetBlockNum(),phase=1;
    if(trace)begin=GetSystemCycle();
#ifdef __DAV_C220_CUBE__
#define TAIL19(TM,TN) { StreamGemm<half,TM,TN> dev; dev.init(pipe,a,b,ring,m,n,k,1,4,depth,stages,group,path); dev.drive19(op,slots,trace!=nullptr,wait,drain); dev.finish(); }
    if(bn==128)TAIL19(256,128)
    else TAIL19(128,256)
#undef TAIL19
    id+=2*cores;
#elif __DAV_C220_VEC__
    g=id>>1;phase=2;
    merge19(pipe,ring,z,tab,op,m,n,bm,bn,group,path%4,slots,chunk,scale,trace!=nullptr,wait);
#endif
    if(trace) {
        GlobalTensor<uint32_t> d;
        d.SetGlobalBuffer((__gm__ uint32_t*)trace+id*32);
        d.SetValue(0,GetSystemCycle()-begin);d.SetValue(1,wait);d.SetValue(2,drain);
        d.SetValue(3,(m/bm*(n/bn)+cores-1-g)/cores);d.SetValue(4,slots);d.SetValue(5,g);
        d.SetValue(6,phase);d.SetValue(7,19);
    }
}
