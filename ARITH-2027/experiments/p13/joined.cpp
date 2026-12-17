#include "kernel_operator.h"
using namespace AscendC;
#ifdef __DAV_C220_VEC__
#include "repack.hpp"
#elif __DAV_C220_CUBE__
#include "stream.hpp"
template<int BM,int BN>
__aicore__ inline void joinQueued(TPipe &pipe,GM_ADDR p,GM_ADDR q,GM_ADDR z,int k,int mode,int layout,int depth,int stages,
                                   int style,int sw,int w,int slots,int count,int steps) {
    StreamGemm<half,BM,BN> dev;
    dev.init(pipe,p,q,z,128,128,k,mode,layout,depth,stages,1,style*4);
    const int g=GetBlockIdx(),cores=GetBlockNum();
    for(int i=0;i<steps;i++) {
        const int j=i%slots;
        CrossCoreWaitFlag(3+j);
        dev.pairbody(g+i*w*cores,min(w,count-i*w),g+j*w*cores,i==0);
        if(sw&1) CrossCoreSetFlag<2,PIPE_MTE2>(8+j);
        else CrossCoreSetFlag<2,PIPE_FIX>(8+j);
    }
    dev.finish();
}
#endif
extern "C" __global__ __aicore__ void ar_join(GM_ADDR x,GM_ADDR y,GM_ADDR z,GM_ADDR p,GM_ADDR q,
       int k,int batch,int share,int mode,int layout,int depth,int stages,int chunk,int group,int style,int sw,float a,float inv) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_MIX_AIC_1_2);
    TPipe pipe;
    const int id=GetBlockIdx(),cores=GetBlockNum(),tag=group-217;
    const int w=(tag&7)+1,slots=tag/8+2;
    const int raw=128*k,packed=raw*mode;
#ifdef __DAV_C220_VEC__
    const int g=id>>1,lane=id&1;
#else
    const int g=id;
#endif
    const int count=(batch/2+cores-g-1)/cores,steps=(count+w-1)/w;
#ifdef __DAV_C220_VEC__
    PackV2 v;
    v.init(pipe,k,128,128,128,depth,layout,mode,chunk,0,a,inv);
    if(share==1) v.run(x,p,raw,0,id,2*cores,false);
    else v.run(y,q,raw,0,id,2*cores,true);
    CrossCoreSetFlag<0,PIPE_MTE3>(2);
    CrossCoreWaitFlag(2);
    const bool byBatch=sw&2;
    const int off=byBatch?0:lane,len=byBatch?1:2;
    for(int i=0;i<steps;i++) {
        int j=i%slots, base=g+i*w*cores, at=g+j*w*cores;
        const int used=min(w,count-i*w);
        if(i>=slots) CrossCoreWaitFlag(8+j);
        for(int r=0;r<used;++r) {
            for(int t=byBatch?lane:0;t<2;t+=byBatch?2:1) {
                int src=2*(base+r*cores)+t,dst=2*(at+r*cores)+t;
                if(share==2) v.run(x+4ul*src*raw,p+2ul*dst*packed,raw,0,off,len,false);
                else v.run(y+4ul*src*raw,q+2ul*dst*packed,raw,0,off,len,true);
            }
        }
        CrossCoreSetFlag<2,PIPE_MTE3>(3+j);
    }
    for(int i=max(0,steps-slots);i<steps;i++) CrossCoreWaitFlag(8+i%slots);
#elif __DAV_C220_CUBE__
    if(share==1)joinQueued<128,256>(pipe,p,q,z,k,mode,layout,depth,stages,style,sw,w,slots,count,steps);
    else joinQueued<256,128>(pipe,p,q,z,k,mode,layout,depth,stages,style,sw,w,slots,count,steps);
#endif
}
