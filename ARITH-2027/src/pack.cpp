#include "kernel_operator.h"
using namespace AscendC;
#ifdef __DAV_C220_VEC__
#include "encode.hpp"
#elif __DAV_C220_CUBE__
#include "cube.hpp"
#endif

extern "C" __global__ __aicore__ void mpg_pack(GM_ADDR x,GM_ADDR y,GM_ADDR p,GM_ADDR q,
                      int na,int nb,int mode,float a,float inv,int chunk,int side,int aw,int bw) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
#ifdef __DAV_C220_VEC__
    TPipe pipe;
    Encoder v;
    v.init(pipe);
    int id=GetBlockIdx(), lanes=GetBlockNum();
    if(side!=2) v.run(x,p,na,0,na,id,lanes,mode,a,inv,chunk,aw,false);
    if(side!=1) v.run(y,q,nb,0,nb,id,lanes,mode,a,inv,chunk,bw,true);
#endif
}
