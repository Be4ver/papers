#include "kernel_operator.h"
using namespace AscendC;
#ifdef __DAV_C220_VEC__
#include "encode.hpp"
#elif __DAV_C220_CUBE__
#include "cube.hpp"
#endif

extern "C" __global__ __aicore__ void mpg_fused(GM_ADDR x,GM_ADDR y,GM_ADDR z,GM_ADDR p,GM_ADDR q,
           int m,int n,int k,int tm,int tn,int group,int order,float a,float inv,int chunk,int stripe,GM_ADDR trace) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_MIX_AIC_1_2);
    TPipe pipe;
    int id=GetBlockIdx(),cores=GetBlockNum(),count=(m+stripe-1)/stripe;
    uint64_t t0=0,wait=0,t=0;
    if(trace) t0=GetSystemCycle();
#ifdef __DAV_C220_VEC__
    Encoder v;
    v.init(pipe);
    v.run(y,q,n*k,0,n*k,id,2*cores,2,a,inv,chunk,order>=100?n:0,true);
    for(int i=0;i<count;i++) {
        int row=i*stripe;
        v.run(x,p,m*k,row*k,min(stripe,m-row)*k,id,2*cores,2,a,inv,chunk,order>=100?k:0,false);
        if(trace) t=GetSystemCycle();
        if(i>=2) CrossCoreWaitFlag(8+(i&1));
        // All MTE3 writers finish before any AIC can read this row band.
        CrossCoreSetFlag<0,PIPE_MTE3>(2);
        CrossCoreWaitFlag(2);
        CrossCoreSetFlag<2,PIPE_MTE3>(3+(i&1));
        if(trace) wait+=GetSystemCycle()-t;
    }
    if(trace) t=GetSystemCycle();
    for(int i=max(0,count-2);i<count;i++) CrossCoreWaitFlag(8+(i&1));
    if(trace) wait+=GetSystemCycle()-t;
#elif __DAV_C220_CUBE__
    TileGemm<half> dev;
    dev.init(pipe,p,q,z,m,n,k,m*k,n*k,2);
    for(int i=0;i<count;i++) {
        if(trace) t=GetSystemCycle();
        CrossCoreWaitFlag(3+(i&1));
        if(trace) wait+=GetSystemCycle()-t;
        dev.run(i*stripe,min(stripe,m-i*stripe),1,0,tm,tn,group,order);
        CrossCoreSetFlag<2,PIPE_FIX>(8+(i&1));
    }
    id+=2*cores;
#endif
    if(trace) {
        GlobalTensor<uint32_t> out;
        out.SetGlobalBuffer((__gm__ uint32_t*)trace+id*32);
        out.SetValue(0,GetSystemCycle()-t0);
        out.SetValue(1,wait);
    }
}
