#include "kernel_operator.h"
using namespace AscendC;
#ifdef __DAV_C220_VEC__
#include "merge24.hpp"
#endif
extern "C" __global__ __aicore__ void ar_sum3(GM_ADDR mainGM,GM_ADDR leftGM,GM_ADDR rightGM,
                  int total,int op,float scale,GM_ADDR tab) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
#ifdef __DAV_C220_VEC__
    constexpr int chunk=4096;
    TPipe pipe;
    TQue<TPosition::VECIN,2> a,b,d;
    TQue<TPosition::VECOUT,2> c;
    pipe.InitBuffer(a,2,chunk*4);pipe.InitBuffer(b,2,chunk*4);
    pipe.InitBuffer(c,2,chunk*4);pipe.InitBuffer(d,2,chunk*4);
    GlobalTensor<float> mh,lh,hl;
    mh.SetGlobalBuffer((__gm__ float*)mainGM);
    lh.SetGlobalBuffer((__gm__ float*)leftGM);
    hl.SetGlobalBuffer((__gm__ float*)rightGM);
    float sx=1.f,sy=1.f;
    if(tab) {
        GlobalTensor<float> factors;
        factors.SetGlobalBuffer((__gm__ float*)tab);
        sx=factors.GetValue(642);sy=factors.GetValue(643);
    }
    for(int i=GetBlockIdx()*chunk;i<total;i+=GetBlockNum()*chunk) {
        auto u=a.AllocTensor<float>();auto v=b.AllocTensor<float>();auto r=d.AllocTensor<float>();
        DataCopy(u,mh[i],chunk);
        DataCopy(v,lh[i],chunk);
        DataCopy(r,hl[i],chunk);
        a.EnQue(u);b.EnQue(v);d.EnQue(r);
        u=a.DeQue<float>();v=b.DeQue<float>();r=d.DeQue<float>();
        auto w=c.AllocTensor<float>();
        sum24(w,u,v,r,chunk,op,scale,sx,sy,tab!=nullptr);
        a.FreeTensor(u);b.FreeTensor(v);d.FreeTensor(r);
        c.EnQue(w);w=c.DeQue<float>();
        DataCopy(mh[i],w,chunk);
        c.FreeTensor(w);
    }
#endif
}
