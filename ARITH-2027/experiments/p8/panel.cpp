#include "kernel_operator.h"
using namespace AscendC;
#ifdef __DAV_C220_VEC__
#include "repack.hpp"
#elif __DAV_C220_CUBE__
#include "stream.hpp"
#endif
extern "C" __global__ __aicore__ void ar_panel(GM_ADDR x,GM_ADDR y,GM_ADDR z,GM_ADDR p,GM_ADDR q,
        int k,int batch,int mode,int layout,int depth,int stages,int chunk,int group,int cache,int slots,float a,float inv) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_MIX_AIC_1_2);
    TPipe pipe;
    const int id=GetBlockIdx(),cores=GetBlockNum(),D=depth/mode,panels=k/D;
#ifdef __DAV_C220_VEC__
    const int g=id>>1, lane=id&1;
#else
    const int g=id;
#endif
    const int count=(batch+cores-g-1)/cores,steps=count*panels;
#ifdef __DAV_C220_VEC__
    PackV2 v;
    v.init(pipe,k,128,128,128,depth,layout,mode,chunk&0x4ffff,0,a,inv);
    const bool separate=(group-1)&1;
    const int off=separate?0:lane,len=separate?1:2;
    for(int e=0;e<steps;++e) {
        const int j=e%slots, t=e%panels;
        const int src=(g+(e/panels)*cores)*128*k,dst=(g+j*cores)*128*depth;
        if(e>=slots)CrossCoreWaitFlag(8+j);
        if(!separate||!lane)v.run(x+4ul*src,p+2ul*dst,128*D,0,off,len,false,1.f,t);
        if(!separate||lane)v.run(y+4ul*src,q+2ul*dst,128*D,0,off,len,true,1.f,t);
        CrossCoreSetFlag<2,PIPE_MTE3>(3+j);
    }
    for(int e=max(0,steps-slots);e<steps;++e)CrossCoreWaitFlag(8+e%slots);
#elif __DAV_C220_CUBE__
    StreamGemm<half,128,128> dev;
    dev.init(pipe,p,q,z,128,128,k,mode,layout,depth,stages,1,8+64*cache);
    dev.process_panels(g,steps,panels,slots,(group-1)>>1);
    dev.finish();
#endif
}
