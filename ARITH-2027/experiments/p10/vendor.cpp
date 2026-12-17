#include "acl/acl.h"
#include "aclnnop/aclnn_gemm.h"
#include "aclnnop/aclnn_matmul.h"
#include "aclnnop/aclnn_mm.h"
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#define REQUIRE(x) do { auto code=(x); if(code) { std::fprintf(stderr,"vendor runtime failure %d line %d: %s\n",int(code),__LINE__,#x);std::exit(8); } }while(0)
static aclrtStream testStream;
static aclrtEvent timer[2];
extern "C" void vendor_start() {
    REQUIRE(aclrtCreateStream(&testStream));
    for(auto &t:timer) REQUIRE(aclrtCreateEvent(&t));
}
extern "C" void vendor_end() {
    REQUIRE(aclrtSynchronizeStream(testStream));
    for(auto &t:timer) REQUIRE(aclrtDestroyEvent(t));
    REQUIRE(aclrtDestroyStream(testStream));
}
static aclTensor* nd(void *p,int m,int n,aclDataType dtype) {
    int64_t shape[]={m,n},strides[]={n,1};
    return aclCreateTensor(shape,2,dtype,strides,0,ACL_FORMAT_ND,shape,2,p);
}
extern "C" int vendor_event(int which,int native,int m,int n,int k,void* x,void* y,void* z,void* zero,
                             int warm,int reps,double *times,uint64_t *amount) {
    auto typ=native?ACL_FLOAT16:ACL_FLOAT;
    aclTensor *a=nd(x,m,k,typ),*b=nd(y,k,n,typ),*d=nd(z,m,n,ACL_FLOAT);
    aclTensor *c=which==3?nd(zero,m,n,ACL_FLOAT):nullptr;
    uint64_t bytes=0;
    void *work=nullptr;
    aclOpExecutor *exec=nullptr;
    REQUIRE(aclrtSynchronizeStream(testStream));
    int status=which==1?aclnnMmGetWorkspaceSize(a,b,d,0,&bytes,&exec):
               which==2?aclnnMatmulGetWorkspaceSize(a,b,d,0,&bytes,&exec):
               aclnnGemmGetWorkspaceSize(a,b,c,1.f,0.f,0,0,d,0,&bytes,&exec);
    if(status==0) {
        REQUIRE(aclSetAclOpExecutorRepeatable(exec));
        if(bytes) REQUIRE(aclrtMalloc(&work,bytes,ACL_MEM_MALLOC_HUGE_FIRST));
        for(int i=-warm;i<reps;++i) {
            REQUIRE(aclrtRecordEvent(timer[0],testStream));
            status=which==1?aclnnMm(work,bytes,exec,testStream):
                   which==2?aclnnMatmul(work,bytes,exec,testStream):aclnnGemm(work,bytes,exec,testStream);
            if(status) break;
            REQUIRE(aclrtRecordEvent(timer[1],testStream));
            REQUIRE(aclrtSynchronizeStream(testStream));
            if(i>=0) {
                float ms=0;
                REQUIRE(aclrtEventElapsedTime(&ms,timer[0],timer[1]));
                times[i]=1000.*ms;
            }
        }
        REQUIRE(aclrtSynchronizeStream(testStream));
        if(work) REQUIRE(aclrtFree(work));
    }
    *amount=bytes;
    if(exec) REQUIRE(aclDestroyAclOpExecutor(exec));
    REQUIRE(aclDestroyTensor(a));REQUIRE(aclDestroyTensor(b));REQUIRE(aclDestroyTensor(d));
    if(c) REQUIRE(aclDestroyTensor(c));
    return status;
}
