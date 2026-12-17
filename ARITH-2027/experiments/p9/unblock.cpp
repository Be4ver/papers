#include "kernel_operator.h"
using namespace AscendC;
#ifdef __DAV_C220_VEC__
union ExpTile {uint32_t bits;float val;};
__aicore__ inline float ar_power(int e){
    ExpTile x;x.bits=uint32_t(e+127)<<23;
    return x.val;
}
#endif
extern "C" __global__ __aicore__ void ar_unblock(GM_ADDR z,GM_ADDR dest,GM_ADDR scratch,int m,int n) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
#ifdef __DAV_C220_VEC__
    TPipe pipe;
    TQue<TPosition::VECIN,2> in;
    TQue<TPosition::VECOUT,2> out;
    constexpr int L=32*128;
    pipe.InitBuffer(in,2,L*4);pipe.InitBuffer(out,2,L*4);
    GlobalTensor<float> src,dst,t;
    src.SetGlobalBuffer((__gm__ float*)z);dst.SetGlobalBuffer((__gm__ float*)dest);
    t.SetGlobalBuffer((__gm__ float*)scratch);
    const int cols=n/128;
    for(int i=GetBlockIdx();i<(m/32)*cols;i+=GetBlockNum()) {
        const int r=i/cols,c=i%cols,begin=r*32*n+c*128;
        auto v=in.AllocTensor<float>();
        DataCopy(v,src[begin],DataCopyParams{32,16,uint16_t((n-128)/8),0});
        const int e=-int(t.GetValue(576+r/4))-int(t.GetValue(608+c));
        int e1=min(126,max(-126,e));
        in.EnQue(v);
        v=in.DeQue<float>();
        auto b=out.AllocTensor<float>();
        Muls(b,v,ar_power(e1),L);
        if(e!=e1) {
            PipeBarrier<PIPE_V>();
            Muls(b,b,ar_power(e-e1),L);
        }
        in.FreeTensor(v);
        out.EnQue(b);
        b=out.DeQue<float>();
        DataCopy(dst[begin],b,DataCopyParams{32,16,0,uint16_t((n-128)/8)});
        out.FreeTensor(b);
    }
#endif
}
