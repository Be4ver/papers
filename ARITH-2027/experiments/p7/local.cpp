#include "kernel_operator.h"
using namespace AscendC;
#ifdef __DAV_C220_VEC__
#include "repack.hpp"
#elif __DAV_C220_CUBE__
#include "stream.hpp"
#endif
extern "C" __global__ __aicore__ void ar_local(GM_ADDR x,GM_ADDR y,GM_ADDR z,GM_ADDR p,GM_ADDR q,
       int k,int batch,int share,int mode,int layout,int depth,int stages,int chunk,int group,int style,int sw,float a,float inv) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_MIX_AIC_1_2);
    TPipe pipe;
    const int id=GetBlockIdx(),cores=GetBlockNum(),tag=group-161;
    const int w=(tag&7)+1, slots=((tag>>3)&3)+2;
    const int raw=128*k,packed=raw*(mode==2?2:1);
#ifdef __DAV_C220_VEC__
    const int g=id>>1,lane=id&1;
#else
    const int g=id;
#endif
    const int count=(batch+cores-g-1)/cores,steps=(count+w-1)/w;
#ifdef __DAV_C220_VEC__
    PackV2 v;
    v.init(pipe,k,128,128,128,depth,layout,mode,chunk,0,a,inv);
    if(share) {
        if(share==1) v.run(x,p,raw,0,id,2*cores,false);
        else v.run(y,q,raw,0,id,2*cores,true);
        CrossCoreSetFlag<0,PIPE_MTE3>(2);
        CrossCoreWaitFlag(2);
    }
    const bool separate=(tag&32)&&!share;
    const int off=separate?0:lane,len=separate?1:2;
    for(int i=0;i<steps;i++) {
        const int j=i%slots, base=g+i*w*cores,at=g+j*w*cores;
        const int used=min(w,count-i*w);
        if(i>=slots) CrossCoreWaitFlag(8+j);
        for(int r=0;r<used;++r) {
            int src=base+r*cores,dst=at+r*cores;
            if(share!=1&&(!separate||!lane))v.run(x+4ul*src*raw,p+2ul*dst*packed,raw,0,off,len,false);
            if(share!=2&&(!separate||lane))v.run(y+4ul*src*raw,q+2ul*dst*packed,raw,0,off,len,true);
        }
        CrossCoreSetFlag<2,PIPE_MTE3>(3+j);
    }
    for(int i=max(0,steps-slots);i<steps;i++) CrossCoreWaitFlag(8+i%slots);
#elif __DAV_C220_CUBE__
    StreamGemm<half,128,128> dev;
    dev.init(pipe,p,q,z,128,128,k,mode,layout,depth,stages,1,style*4);
    for(int i=0;i<steps;i++) {
        const int j=i%slots;
        CrossCoreWaitFlag(3+j);
        dev.local_batch(g+i*w*cores,min(w,count-i*w),g+j*w*cores,share,i==0);
        if(sw) CrossCoreSetFlag<2,PIPE_MTE2>(8+j);
        else CrossCoreSetFlag<2,PIPE_FIX>(8+j);
    }
    dev.finish();
#endif
}
