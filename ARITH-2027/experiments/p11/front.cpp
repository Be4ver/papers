#include "kernel_operator.h"
using namespace AscendC;
struct RectFront {
    int r,c,h,w;
    // The returned rectangles are disjoint on the output. At most one
    // frontier advances after wave zero. Encoded data remain live until exit.
    __aicore__ inline void select(int m,int n,int rows,int cols,int mode,int i) {
        const bool vertical=!(mode&1);
        const bool middle=mode>2;
        const int last=middle?3:2;
        r=0;c=0;h=rows;w=cols;
        if(i==last) {
            h=m;w=n;
            if(vertical) { c=cols;w=n-c; }
            else { r=rows;h=m-r; }
            return;
        }
        const int target=vertical?rows:cols;
        const int full=vertical?m:n;
        const int unit=vertical?256:128;
        const int halfcut=middle?target/(2*unit)*unit:target;
        const int begin=(!i?0:(i==1?halfcut:target));
        const int end=(!i?halfcut:(i==last-1?full:target));
        if(vertical) {r=begin;h=end-begin;}
        else {c=begin;w=end-begin;}
    }
};
#ifdef __DAV_C220_VEC__
#include "repack.hpp"
#elif __DAV_C220_CUBE__
#include "stream.hpp"
template<class T> __aicore__ inline void frontCube(TPipe &pipe,GM_ADDR p,GM_ADDR q,GM_ADDR z,int m,int n,int k,
        int mode,int layout,int depth,int stages,int group,int sw,int rows,int cols,int strategy,
        int steps,bool trace,uint64_t &wait,uint64_t &first) {
    StreamGemm<T,256,128> dev;
    dev.init(pipe,p,q,z,m,n,k,mode,layout,depth,stages,group,sw);
    for(int i=0;i<steps;i++) {
        RectFront r;r.select(m,n,rows,cols,strategy,i);
        uint64_t start=0;
        if(trace) start=GetSystemCycle();
        CrossCoreWaitFlag(3+i);
        if(trace) {
            wait+=GetSystemCycle()-start;
            if(i==0) first=wait;
        }
        dev.run(1,0,r.r,r.h,r.c,r.w);
    }
    dev.finish();
    CrossCoreSetFlag<2,PIPE_FIX>(8);
}
#endif
extern "C" __global__ __aicore__ void ar_front(GM_ADDR x,GM_ADDR y,GM_ADDR z,GM_ADDR p,GM_ADDR q,
                 int m,int n,int k,int mode,int layout,int depth,int stages,int group,int sw,
                 int chunk,int native,int cuts,float a,float inv,GM_ADDR trace,int strategy) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_MIX_AIC_1_2);
    TPipe pipe;
    int id=GetBlockIdx(),cores=GetBlockNum();
    const int rows=cuts&65535,cols=cuts>>16;
    const int steps=strategy<=2?3:4;
    uint64_t begin=0,wait=0,first=0;
    if(trace) begin=GetSystemCycle();
#ifdef __DAV_C220_VEC__
    PackV2 v;
    v.init(pipe,k,n,256,128,depth,layout,mode,chunk,native,a,inv);
    for(int i=0;i<steps;i++) {
        RectFront r;r.select(m,n,rows,cols,strategy,i);
        if(!i||r.r) v.run(x,p,r.h*k,r.r*k,id,2*cores,false);
        if(!i||r.c) v.run(y,q,r.w*k,r.c*k,id,2*cores,true);
        uint64_t start=0;
        if(trace) start=GetSystemCycle();
        CrossCoreSetFlag<0,PIPE_MTE3>(2);
        CrossCoreWaitFlag(2);
        CrossCoreSetFlag<2,PIPE_MTE3>(3+i);
        if(trace) {
            wait+=GetSystemCycle()-start;
            if(i==0) first=wait;
        }
    }
    uint64_t start=0;
    if(trace) start=GetSystemCycle();
    CrossCoreWaitFlag(8);
    if(trace) wait+=GetSystemCycle()-start;
#elif __DAV_C220_CUBE__
    if(mode==0) frontCube<float>(pipe,p,q,z,m,n,k,mode,layout,depth,stages,group,sw,rows,cols,strategy,steps,trace!=nullptr,wait,first);
    else frontCube<half>(pipe,p,q,z,m,n,k,mode,layout,depth,stages,group,sw,rows,cols,strategy,steps,trace!=nullptr,wait,first);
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
