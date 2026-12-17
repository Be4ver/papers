#include "kernel_operator.h"
using namespace AscendC;
#ifdef __DAV_C220_CUBE__
#include "stream.hpp"
#endif
extern "C" __global__ __aicore__ void ar_cube(GM_ADDR x,GM_ADDR y,GM_ADDR z,
                 int m,int n,int k,int batch,int share,int mode,int bm,int bn,int layout,
                 int depth,int stages,int group,int sw,int row,int nr,int col,int nc) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIC_ONLY);
#ifdef __DAV_C220_CUBE__
    TPipe pipe;
#define RUN(T,TM,TN) { StreamGemm<T,TM,TN> kernel; kernel.init(pipe,x,y,z,m,n,k,mode,layout,depth,stages,group,sw); kernel.run(batch,share,row,nr,col,nc); kernel.finish(); }
    if(mode==0) {
        if(bn==256) RUN(float,128,256)
        else if(bm==256) RUN(float,256,128)
        else RUN(float,128,128)
    } else {
        if(bn==256) RUN(half,128,256)
        else if(bm==256) RUN(half,256,128)
        else RUN(half,128,128)
    }
#undef RUN
#endif
}
