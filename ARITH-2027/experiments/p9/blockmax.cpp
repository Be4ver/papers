#include "kernel_operator.h"
using namespace AscendC;
extern "C" __global__ __aicore__ void ar_blockmax(GM_ADDR a,GM_ADDR b,GM_ADDR scratch,int m,int n,int k,int kind) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
#ifdef __DAV_C220_VEC__
    TPipe pipe;
    TQue<TPosition::VECIN,2> in;
    TQue<TPosition::VECOUT,1> out;
    TBuf<TPosition::VECCALC> buf,aux;
    constexpr int L=8192;
    pipe.InitBuffer(in,2,L*4);
    pipe.InitBuffer(buf,L*4);
    pipe.InitBuffer(aux,L*4);
    pipe.InitBuffer(out,1,32);
    GlobalTensor<float> x,table;
    table.SetGlobalBuffer((__gm__ float*)scratch);
    auto acc=buf.Get<float>();
    const int left=(kind==1?m:k)/128,right=(kind==1?n:k)/128;
    for(int j=GetBlockIdx();j<left+right;j+=GetBlockNum()) {
        const bool side=j>=left;
        x.SetGlobalBuffer((__gm__ float*)(side?b:a));
        const int idx=side?j-left:j,width=side?n:k,height=side?k:m;
        const bool row=side?(kind!=1):(kind==1);
        const int count=(row?width:height)/64;
        Duplicate(acc,0.f,L);
        PipeBarrier<PIPE_V>();
        for(int i=0;i<count;++i) {
            auto v=in.AllocTensor<float>();
            if(row) DataCopy(v,x[idx*128*width+L*i],L);
            else DataCopy(v,x[idx*128+64*i*width],DataCopyParams{64,16,uint16_t((width-128)/8),0});
            in.EnQue(v);
            v=in.DeQue<float>();
            Abs(v,v,L);
            PipeBarrier<PIPE_V>();
            Max(acc,acc,v,L);
            PipeBarrier<PIPE_V>();
            in.FreeTensor(v);
        }
        auto d=out.AllocTensor<float>();
        ReduceMax(d,acc,aux.Get<float>(),L,false);
        PipeBarrier<PIPE_V>();
        out.EnQue(d);
        d=out.DeQue<float>();
        DataCopy(table[(side?256:0)+8*idx],d,8);
        out.FreeTensor(d);
    }
#endif
}
