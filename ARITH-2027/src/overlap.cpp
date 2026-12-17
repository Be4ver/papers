#include "kernel_operator.h"
using namespace AscendC;
#ifdef __DAV_C220_VEC__
#include "repack.hpp"
#elif __DAV_C220_CUBE__
#include "stream.hpp"
template<class T> __aicore__ inline void consume(TPipe &pipe,GM_ADDR p,GM_ADDR q,GM_ADDR z,int m,int n,int k,
        int mode,int layout,int depth,int stages,int group,int sw,int rows,int cols,int xsteps,
        int steps,bool trace,uint64_t &wait,uint64_t &first) {
    StreamGemm<T,256,128> dev;
    dev.init(pipe,p,q,z,m,n,k,mode,layout,depth,stages,group,sw);
    for(int i=0;i<steps;i++) {
        int r=max(0,i-xsteps+1)*rows;
        int c=i<xsteps?i*cols:0;
        int w=i<xsteps?min(cols,n-c):n;
        uint64_t start=0;
        if(trace) start=GetSystemCycle();
        CrossCoreWaitFlag(3+(i&1));
        if(trace) {
            wait+=GetSystemCycle()-start;
            if(i==0) first=wait;
        }
        dev.run(1,0,r,min(m-r,rows),c,w);
        CrossCoreSetFlag<2,PIPE_FIX>(8+(i&1));
    }
    dev.finish();
}
#endif

extern "C" __global__ __aicore__ void ar_overlap(GM_ADDR x,GM_ADDR y,GM_ADDR z,GM_ADDR p,GM_ADDR q,
                 int m,int n,int k,int mode,int layout,int depth,int stages,int group,int sw,
                 int chunk,int native,int cuts,float a,float inv,GM_ADDR trace) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_MIX_AIC_1_2);
    TPipe pipe;
    int id=GetBlockIdx(),cores=GetBlockNum();
    int rows=cuts&65535,cols=cuts>>16;
    if(cols==0) cols=n;
    int xs=(n+cols-1)/cols,steps=xs+(m+rows-1)/rows-1;
    uint64_t begin=0,wait=0,first=0;
    if(trace) begin=GetSystemCycle();
#ifdef __DAV_C220_VEC__
    PackV2 v;
    v.init(pipe,k,n,256,128,depth,layout,mode,chunk,native,a,inv);
    for(int i=0;i<steps;i++) {
        int r=max(0,i-xs+1)*rows;
        if(!i||i>=xs)
            v.run(x,p,min(rows,m-r)*k,r*k,id,2*cores,false);
        if(i<xs) v.run(y,q,min(cols,n-i*cols)*k,i*cols*k,id,2*cores,true);
        uint64_t start=0;
        if(trace) start=GetSystemCycle();
        if(i>=2) CrossCoreWaitFlag(8+(i&1));
        CrossCoreSetFlag<0,PIPE_MTE3>(2);
        CrossCoreWaitFlag(2);
        CrossCoreSetFlag<2,PIPE_MTE3>(3+(i&1));
        if(trace) {
            wait+=GetSystemCycle()-start;
            if(i==0) first=wait;
        }
    }
    uint64_t start=0;
    if(trace) start=GetSystemCycle();
    for(int i=max(0,steps-2);i<steps;i++) CrossCoreWaitFlag(8+(i&1));
    if(trace) wait+=GetSystemCycle()-start;
#elif __DAV_C220_CUBE__
    if(mode==0) consume<float>(pipe,p,q,z,m,n,k,mode,layout,depth,stages,group,sw,rows,cols,xs,steps,trace!=nullptr,wait,first);
    else consume<half>(pipe,p,q,z,m,n,k,mode,layout,depth,stages,group,sw,rows,cols,xs,steps,trace!=nullptr,wait,first);
    id+=cores*2;
#endif
    if(trace) {
        GlobalTensor<uint32_t> d;
        d.SetGlobalBuffer((__gm__ uint32_t*)trace+id*32);
        d.SetValue(0,GetSystemCycle()-begin);
        d.SetValue(1,wait);
        d.SetValue(2,first);
        d.SetValue(3,steps);
    }
}
