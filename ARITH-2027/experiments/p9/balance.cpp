#include "kernel_operator.h"
using namespace AscendC;
#ifdef __DAV_C220_VEC__
union BalanceBits {uint32_t bits; float val;};
__aicore__ inline int ar_cap(float f) {
    if(f==0.f)return 126;
    BalanceBits x;x.val=f;
    return min(126,140-int((x.bits>>23)&255));
}
__aicore__ inline float ar_pow(int n) {
    BalanceBits x;x.bits=uint32_t(n+127)<<23;
    return x.val;
}
#endif
extern "C" __global__ __aicore__ void ar_balance(GM_ADDR scratch,int m,int n,int k,int kind) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
#ifdef __DAV_C220_VEC__
    GlobalTensor<float> t;
    t.SetGlobalBuffer((__gm__ float*)scratch);
    const int left=(kind==1?m:k)/128,right=(kind==1?n:k)/128;
    int S=0,bad=0;
    if(kind==1) {
        for(int i=0;i<left;++i) {
            const int p=ar_cap(t.GetValue(i*8));
            t.SetValue(512+i,ar_pow(p));t.SetValue(576+i,float(p));
        }
        for(int i=0;i<right;++i) {
            const int q=ar_cap(t.GetValue(256+i*8));
            t.SetValue(544+i,ar_pow(q));t.SetValue(608+i,float(q));
        }
    } else {
        if(kind==2) {
            S=252;
            for(int i=0;i<left;++i) S=min(S,ar_cap(t.GetValue(i*8))+ar_cap(t.GetValue(256+i*8)));
        }
        for(int i=0;i<left;++i) {
            const int l=ar_cap(t.GetValue(i*8)),r=ar_cap(t.GetValue(256+i*8));
            int p=l-(l+r-S)/2;
            if(l+r<S) { ++bad;p=min(126,max(-126,p)); }
            else p=min(min(l,S+126),max(max(-126,S-r),p));
            int q=S-p;
            t.SetValue(512+i,ar_pow(p));t.SetValue(544+i,ar_pow(q));
            t.SetValue(576+i,float(p));t.SetValue(608+i,float(q));
        }
    }
    int first=max(-126,min(126,-S));
    t.SetValue(640,1.f);t.SetValue(641,1.f);
    t.SetValue(642,ar_pow(first));t.SetValue(643,ar_pow(-S-first));
    t.SetValue(648,float(kind));t.SetValue(649,float(S));t.SetValue(650,float(bad));
    t.SetValue(651,float(left));t.SetValue(652,float(right));
#endif
}
