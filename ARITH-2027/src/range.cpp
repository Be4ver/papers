#include "kernel_operator.h"
using namespace AscendC;
extern "C" __global__ __aicore__ void ar_range(GM_ADDR a,GM_ADDR b,GM_ADDR scratch,int na,int nb) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
#ifdef __DAV_C220_VEC__
    TPipe pipe;
    TQue<TPosition::VECIN,2> in;
    TQue<TPosition::VECOUT,1> out;
    TBuf<TPosition::VECCALC> buf,reduce;
    constexpr int D=8192;
    pipe.InitBuffer(in,2,D*4);
    pipe.InitBuffer(buf,D*4);
    pipe.InitBuffer(reduce,D*4);
    pipe.InitBuffer(out,1,32);
    GlobalTensor<float> gm,table;
    table.SetGlobalBuffer((__gm__ float*)scratch);
    auto acc=buf.Get<float>();
    for(int side=0;side<2;side++) {
        gm.SetGlobalBuffer((__gm__ float*)(side==0?a:b));
        int len=side==0?na:nb;
        Duplicate(acc,0.f,D);
        PipeBarrier<PIPE_V>();
        for(int i=GetBlockIdx()*D;i<len;i+=GetBlockNum()*D) {
            auto v=in.AllocTensor<float>();
            int n=min(len-i,D);
            DataCopy(v,gm[i],n);
            in.EnQue(v);
            v=in.DeQue<float>();
            Abs(v,v,n);
            PipeBarrier<PIPE_V>();
            Max(acc,acc,v,n);
            PipeBarrier<PIPE_V>();
            in.FreeTensor(v);
        }
        auto d=out.AllocTensor<float>();
        ReduceMax(d,acc,reduce.Get<float>(),D,false);
        PipeBarrier<PIPE_V>();
        out.EnQue(d);
        d=out.DeQue<float>();
        DataCopy(table[(side*40+GetBlockIdx())*8],d,8);
        out.FreeTensor(d);
    }
#endif
}
