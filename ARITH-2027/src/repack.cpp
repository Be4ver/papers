#include "kernel_operator.h"
using namespace AscendC;
#ifdef __DAV_C220_VEC__
#include "repack.hpp"
#endif
extern "C" __global__ __aicore__ void ar_pack(GM_ADDR x,GM_ADDR y,GM_ADDR p,GM_ADDR q,
                     int na,int nb,int k,int n,int bm,int bn,int depth,int layout,int mode,
                     int chunk,int native,float a,float inv,int a0,int b0,GM_ADDR table) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
#ifdef __DAV_C220_VEC__
    TPipe pipe;
    PackV2 v;
    v.init(pipe,k,n,bm,bn,depth,layout,mode,chunk,native,a,inv);
    float sa=1.f,sb=1.f;
    if(table) {
        GlobalTensor<float> tab;
        tab.SetGlobalBuffer((__gm__ float*)table);
        sa=tab.GetValue(640);sb=tab.GetValue(641);
    }
    if(na) v.run(x,p,na,a0,GetBlockIdx(),GetBlockNum(),false,sa);
    if(nb) v.run(y,q,nb,b0,GetBlockIdx(),GetBlockNum(),true,sb);
#endif
}
