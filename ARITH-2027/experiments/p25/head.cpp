#include "kernel_operator.h"
using namespace AscendC;
#ifdef __DAV_C220_VEC__
#include "repack.hpp"
#elif __DAV_C220_CUBE__
#include "stream.hpp"
#endif
extern "C" __global__ __aicore__ void ar_head(GM_ADDR x,GM_ADDR y,GM_ADDR z,GM_ADDR p,GM_ADDR q,
    int m,int n,int k,int mode,int bm,int bn,int depth,int chunk,int route,GM_ADDR trace) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_MIX_AIC_1_2);
    TPipe pipe;
    const int cut=256*(route/8),r=(route&4)?0:cut,c=(route&4)?cut:0;
    int id=GetBlockIdx(),cores=GetBlockNum();
    uint64_t start=0;
    if(trace) start=GetSystemCycle();
#ifdef __DAV_C220_VEC__
    PackV2 v;
    v.init(pipe,k,n,bm,bn,depth,4,mode,chunk,mode,1.f,1.f);
    if(route&1)v.run(x,p,(m-r)*k,r*k,id,2*cores,false);
    if(route&2)v.run(y,q,(n-c)*k,c*k,id,2*cores,true);
#elif __DAV_C220_CUBE__
    if(mode==1) {
        StreamGemm<half,128,256> d;
        d.init(pipe,x,y,z,m,n,k,1,0,256,2,2,3+4*4);
        d.run(1,0,0,r?r:m,0,c?c:n);
        d.finish();
    } else {
        StreamGemm<float,256,128> d;
        d.init(pipe,x,y,z,m,n,k,0,0,128,2,10,2+4*5);
        d.run(1,0,0,r?r:m,0,c?c:n);
        d.finish();
    }
    id+=2*cores;
#endif
    if(trace) {
        GlobalTensor<uint32_t> t;
        t.SetGlobalBuffer((__gm__ uint32_t*)trace+id*32);
        t.SetValue(0,GetSystemCycle()-start);t.SetValue(1,id);
        t.SetValue(2,r);t.SetValue(3,c);t.SetValue(4,route&3);t.SetValue(5,25);
    }
}
