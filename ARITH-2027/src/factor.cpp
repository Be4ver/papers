#include "kernel_operator.h"
using namespace AscendC;
#ifdef __DAV_C220_VEC__
union ExponentBits {uint32_t bits; float value;};
__aicore__ inline int shiftFor(float x) {
    if(x==0.f) return 0;
    ExponentBits v;
    v.value=x;
    int exponent=int((v.bits>>23)&255)-127;
    return min(126,13-exponent);
}
__aicore__ inline float powTwo(int e) {
    ExponentBits v;
    v.bits=uint32_t(e+127)<<23;
    return v.value;
}
#endif
extern "C" __global__ __aicore__ void ar_factor(GM_ADDR mem,int count,int protect,int pa,int pb) {
    KERNEL_TASK_TYPE_DEFAULT(KERNEL_TYPE_AIV_ONLY);
#ifdef __DAV_C220_VEC__
    GlobalTensor<float> t;
    t.SetGlobalBuffer((__gm__ float*)mem);
    float ma=0.f,mb=0.f;
    if(protect==1) {
        for(int i=0;i<count;i++) {
            ma=max(ma,t.GetValue(8*i));
            mb=max(mb,t.GetValue(320+8*i));
        }
        pa=shiftFor(ma);
        pb=shiftFor(mb);
    }
    int total=-pa-pb;
    int first=min(126,max(-126,total));
    t.SetValue(640,powTwo(pa));
    t.SetValue(641,powTwo(pb));
    t.SetValue(642,powTwo(first));
    t.SetValue(643,powTwo(total-first));
    t.SetValue(644,ma);
    t.SetValue(645,mb);
    t.SetValue(646,float(pa));
    t.SetValue(647,float(pb));
#endif
}
