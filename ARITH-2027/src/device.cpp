#include "kernel_operator.h"
using namespace AscendC;
#ifdef __DAV_C220_VEC__
#include "encode.hpp"
#elif __DAV_C220_CUBE__
#include "cube.hpp"
#endif

extern "C" __global__ __aicore__ void mpg_mat(GM_ADDR x,GM_ADDR y,GM_ADDR z,int m,int n,int k,
                     int na,int nb,int batch,int share,int alg,int tm,int tn,int group,int order) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIC_ONLY);
#ifdef __DAV_C220_CUBE__
    TPipe pipe;
    if(alg==0) {
        TileGemm<float> dev;
        dev.init(pipe,x,y,z,m,n,k,na,nb,0);
        dev.run(0,m,batch,share,tm,tn,group,order);
    } else {
        TileGemm<half> dev;
        dev.init(pipe,x,y,z,m,n,k,na,nb,alg==8?1:alg);
        if(alg==8) { dev.strict(group);return; }
        dev.run(0,m,batch,share,tm,tn,group,order);
    }
#endif
}
