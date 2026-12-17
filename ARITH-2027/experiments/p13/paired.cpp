#include "kernel_operator.h"
using namespace AscendC;
#ifdef __DAV_C220_CUBE__
#include "stream.hpp"
template<class T,int BM,int BN>
__aicore__ inline void pairPlain(TPipe &pipe,GM_ADDR p,GM_ADDR q,GM_ADDR z,int k,int mode,int layout,int depth,int stages,
                                 int style,int count) {
    StreamGemm<T,BM,BN> dev;
    dev.init(pipe,p,q,z,128,128,k,mode,layout,depth,stages,1,style*4);
    if(count>0) dev.pairbody(GetBlockIdx(),count,GetBlockIdx(),true);
    dev.finish();
}
#endif
extern "C" __global__ __aicore__ void ar_pair(GM_ADDR p,GM_ADDR q,GM_ADDR z,
       int k,int batch,int share,int mode,int layout,int depth,int stages,int style) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIC_ONLY);
#ifdef __DAV_C220_CUBE__
    TPipe pipe;
    const int count=(batch/2+GetBlockNum()-GetBlockIdx()-1)/GetBlockNum();
    if(!mode) {
        if(share==1)pairPlain<float,128,256>(pipe,p,q,z,k,mode,layout,depth,stages,style,count);
        else pairPlain<float,256,128>(pipe,p,q,z,k,mode,layout,depth,stages,style,count);
    } else {
        if(share==1)pairPlain<half,128,256>(pipe,p,q,z,k,mode,layout,depth,stages,style,count);
        else pairPlain<half,256,128>(pipe,p,q,z,k,mode,layout,depth,stages,style,count);
    }
#endif
}
