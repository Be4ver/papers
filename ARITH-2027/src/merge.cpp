#include "kernel_operator.h"
using namespace AscendC;
extern "C" __global__ __aicore__ void ar_merge(GM_ADDR x,GM_ADDR y,GM_ADDR z,int total,int op,float scale,int chunk,GM_ADDR tab) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
#ifdef __DAV_C220_VEC__
    TPipe pipe;
    TQue<TPosition::VECIN,2> a,b;
    TQue<TPosition::VECOUT,2> c;
    pipe.InitBuffer(a,2,chunk*4);
    pipe.InitBuffer(b,2,chunk*4);
    pipe.InitBuffer(c,2,chunk*4);
    GlobalTensor<float> xx,yy,zz;
    xx.SetGlobalBuffer((__gm__ float*)x);
    yy.SetGlobalBuffer((__gm__ float*)y);
    float sx=1.f,sy=1.f;
    if(tab) {
        GlobalTensor<float> factors;
        factors.SetGlobalBuffer((__gm__ float*)tab);
        sx=factors.GetValue(642);
        sy=factors.GetValue(643);
    }
    zz.SetGlobalBuffer((__gm__ float*)z);
    for(int i=GetBlockIdx()*chunk;i<total;i+=GetBlockNum()*chunk) {
        int len=min(chunk,total-i);
        auto u=a.AllocTensor<float>();
        auto v=b.AllocTensor<float>();
        DataCopy(u,xx[i],len);
        if(op>=6) DataCopy(v,yy[i],len);
        a.EnQue(u); b.EnQue(v);
        u=a.DeQue<float>(); v=b.DeQue<float>();
        auto w=c.AllocTensor<float>();
        if(op==6) {
            Muls(u,u,63.0f,len);
            PipeBarrier<PIPE_V>();
            Add(w,u,v,len);
            PipeBarrier<PIPE_V>();
            Muls(w,w,1.f/64.f,len);
        } else if(op==7) {
            Muls(v,v,scale,len);
            PipeBarrier<PIPE_V>();
            Add(w,u,v,len);
        } else Muls(w,u,sx,len);
        if(op>=6&&tab) {
            PipeBarrier<PIPE_V>();
            Muls(w,w,sx,len);
        }
        if(sy!=1.f) {
            PipeBarrier<PIPE_V>();
            Muls(w,w,sy,len);
        }
        a.FreeTensor(u); b.FreeTensor(v);
        c.EnQue(w);
        w=c.DeQue<float>();
        DataCopy(zz[i],w,len);
        c.FreeTensor(w);
    }
#endif
}
