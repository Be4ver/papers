#include "kernel_operator.h"
using namespace AscendC;
#ifdef __DAV_C220_CUBE__
#define AR_CONTROLS
#include "stream.hpp"
#endif
extern "C" __global__ __aicore__ void ar_ctrl(GM_ADDR x,GM_ADDR y,GM_ADDR z,
                 int m,int n,int k,int batch,int share,int op,int bm,int bn,int layout,
                 int depth,int stages,int group,int sw) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIC_ONLY);
#ifdef __DAV_C220_CUBE__
    TPipe pipe;
#define CTRL(TM,TN) { StreamGemm<half,TM,TN> dev; dev.init(pipe,x,y,z,m,n,k,1,layout,depth,stages,group,sw); dev.control(batch,share,op); dev.finish(); }
    if(bn==256) CTRL(128,256)
    else if(bm==256) CTRL(256,128)
    else CTRL(128,128)
#undef CTRL
#endif
}
