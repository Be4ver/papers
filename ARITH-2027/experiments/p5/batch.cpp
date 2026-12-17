#include "kernel_operator.h"
using namespace AscendC;
#ifdef __DAV_C220_VEC__
#include "repack.hpp"
#elif __DAV_C220_CUBE__
#include "stream.hpp"
#endif
extern "C" __global__ __aicore__ void ar_batch(GM_ADDR x,GM_ADDR y,GM_ADDR z,GM_ADDR p,GM_ADDR q,
       int k,int batch,int share,int mode,int layout,int depth,int stages,int chunk,int group,float a,float inv) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_MIX_AIC_1_2);
    TPipe pipe;
    int id=GetBlockIdx(),cores=GetBlockNum();
    bool ring=group>128;
    int width=cores*(group-(ring?128:64));
    int steps=(batch+width-1)/width;
    int raw=128*k,packed=raw*(mode==2?2:1);
#ifdef __DAV_C220_VEC__
    PackV2 v;
    v.init(pipe,k,128,128,128,depth,layout,mode,chunk,0,a,inv);
    for(int i=0;i<steps;i++) {
        const int first=i*width;
        const int at=ring?((i&1)*width):first;
        const int used=min(width,batch-first);
        if(i>=2) {
            CrossCoreWaitFlag(8+(i&1));
            CrossCoreSetFlag<0,PIPE_MTE3>(1);
            CrossCoreWaitFlag(1);
        }
        if(!i||share!=1)
            v.run(x+4ul*first*raw,p+2ul*at*packed,raw*(share==1?1:used),0,id,2*cores,false);
        if(!i||share!=2)
            v.run(y+4ul*first*raw,q+2ul*at*packed,raw*(share==2?1:used),0,id,2*cores,true);
        CrossCoreSetFlag<0,PIPE_MTE3>(2);
        CrossCoreWaitFlag(2);
        CrossCoreSetFlag<2,PIPE_MTE3>(3+(i&1));
    }
    for(int i=max(0,steps-2);i<steps;i++) CrossCoreWaitFlag(8+(i&1));
#elif __DAV_C220_CUBE__
    StreamGemm<half,128,128> dev;
    dev.init(pipe,p,q,z,128,128,k,mode,layout,depth,stages,1,8);
    for(int i=0;i<steps;i++) {
        int first=i*width;
        int at=ring?((i&1)*width):first;
        CrossCoreWaitFlag(3+(i&1));
        dev.portion(first,min(width,batch-first),at,share);
        CrossCoreSetFlag<2,PIPE_FIX>(8+(i&1));
    }
    dev.finish();
#endif
}
