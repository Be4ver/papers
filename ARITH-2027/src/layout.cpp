#include "kernel_operator.h"
using namespace AscendC;
#ifdef __DAV_C220_VEC__
class MpgLayout {
    TQue<TPosition::VECIN,2> qi;
    TQue<TPosition::VECOUT,2> qo;
public:
    __aicore__ inline void init(TPipe &pipe) {
        pipe.InitBuffer(qi,2,10240*4);
        pipe.InitBuffer(qo,2,10240*4);
    }
    __aicore__ inline void reshape(GM_ADDR src,GM_ADDR dst,int m,int n,int crop,int unit) {
        GlobalTensor<float> x,y;
        x.SetGlobalBuffer((__gm__ float*)src);
        y.SetGlobalBuffer((__gm__ float*)dst);
        const int pitch=(n+unit-1)/unit*unit,rows=crop?m:(m+unit-1)/unit*unit;
        int len=(n+7)/8*8;
        for(int i=GetBlockIdx();i<rows;i+=GetBlockNum()) {
            auto h=qo.AllocTensor<float>();
            if(i>=m) Duplicate(h,0.0f,pitch);
            else {
                auto t=qi.AllocTensor<float>();
                if(crop) DataCopy(t,x[i*pitch],pitch);
                else DataCopyPad(t,x[i*n],DataCopyExtParams{1,uint32_t(n*4),0,0,0},
                                  DataCopyPadExtParams<float>{true,0,uint8_t(len-n),0.0f});
                qi.EnQue(t);
                t=qi.DeQue<float>();
                Adds(h,t,0.0f,len);
                if(!crop && len<pitch) Duplicate(h[len],0.0f,pitch-len);
                qi.FreeTensor(t);
            }
            qo.EnQue(h);
            h=qo.DeQue<float>();
            if(crop) DataCopyPad(y[i*n],h,DataCopyExtParams{1,uint32_t(n*4),0,0,0});
            else DataCopy(y[i*pitch],h,pitch);
            qo.FreeTensor(h);
        }
    }
    __aicore__ inline void scale(GM_ADDR src,GM_ADDR dst,GM_ADDR table,int m,int n,int which) {
        GlobalTensor<float> x,y,f;
        x.SetGlobalBuffer((__gm__ float*)src);
        y.SetGlobalBuffer((__gm__ float*)dst);
        f.SetGlobalBuffer((__gm__ float*)table);
        int cols=n/128;
        for(int id=GetBlockIdx();id<m/32*cols;id+=GetBlockNum()) {
            int r=id/cols,c=id%cols,idx=r*32*n+c*128;
            float mul=which==1?f.GetValue(r/4):f.GetValue(128+c);
            if(which==3) mul=1.0f/(mul*f.GetValue(r/4));
            auto t=qi.AllocTensor<float>();
            DataCopy(t,x[idx],DataCopyParams{32,16,uint16_t((n-128)/8),0});
            qi.EnQue(t);
            t=qi.DeQue<float>();
            auto h=qo.AllocTensor<float>();
            Muls(h,t,mul,4096);
            qi.FreeTensor(t);
            qo.EnQue(h);
            h=qo.DeQue<float>();
            DataCopy(y[idx],h,DataCopyParams{32,16,0,uint16_t((n-128)/8)});
            qo.FreeTensor(h);
        }
    }
};
#endif
extern "C" __global__ __aicore__ void mpg_layout(GM_ADDR a,GM_ADDR b,GM_ADDR p,GM_ADDR q,GM_ADDR table,
                int m,int n,int k,int act) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
#ifdef __DAV_C220_VEC__
    TPipe pipe;
    MpgLayout op;
    op.init(pipe);
    int unit=act>=4?128:16;
    if(act==0||act==4) {
        op.reshape(a,p,m,k,0,unit);
        op.reshape(b,q,k,n,0,unit);
    } else if(act==1||act==5) op.reshape(a,p,m,n,1,unit);
    else if(act==2) {
        op.scale(a,p,table,m,k,1);
        op.scale(b,q,table,k,n,2);
    } else op.scale(a,p,table,m,n,3);
#endif
}
