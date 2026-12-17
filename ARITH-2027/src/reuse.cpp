// Additional host driver. Link to the *same* device archive as P2.
// For each invocation, all distinct operands start in ND and only C_last is returned.
#include "host.cpp"
#include <vector>
extern "C" void measure_reuse(PlanV2 *desc,Byte **buf,Byte *series,int fixed,int repeats,int fresh,
                              int warm,int count,double *out) {
    auto d=*desc;
    const int n=d.m, nn=n*n;
    const int alg=d.alg;
    if(!(d.m==d.n&&d.n==d.k&&d.batch==1&&d.share==0&&d.version==3&&d.native==0&&
       d.protect==0&&d.stripe==0&&d.scope==0&&(alg==-1||alg==0||alg==2)&&
       (alg==2?(d.layout==1||d.layout==4):d.layout==0)&&fixed>=1&&fixed<=3&&repeats>0&&
       repeats<=128&&series&&n<=2048)) std::abort();
    auto x=buf[0],y=buf[1],c=buf[2],p=buf[3],q=buf[4];
    size_t len=size_t(nn)*4;
    auto ax=[&](int j){return fixed==2?series+len*j:x;};
    auto by=[&](int j){return fixed==1?series+len*j:y;};
    std::vector<aclTensor*> a(repeats),b(repeats),z(repeats);
    std::vector<aclOpExecutor*> ex(repeats);
    std::vector<uint64_t> bytes(repeats);
    uint64_t need=0;
    void *ws=nullptr;
    if(alg==-1) {
        for(int j=0;j<repeats;j++) {
            a[j]=mat_tensor(ax(j),n,n,ACL_FLOAT);b[j]=mat_tensor(by(j),n,n,ACL_FLOAT);
            z[j]=mat_tensor(c,n,n,ACL_FLOAT);
            CK(aclnnMatmulGetWorkspaceSize(a[j],b[j],z[j],0,&bytes[j],&ex[j]));
            CK(aclSetAclOpExecutorRepeatable(ex[j]));
            need=std::max(need,bytes[j]);
        }
        if(need) ws=reserve_gm(need);
    }
    CK(aclrtSynchronizeStream(stream));
    for(int i=-warm;i<count;i++) {
        CK(aclrtRecordEvent(ev[0],stream));
        for(int j=0;j<repeats;j++) {
            auto A=ax(j),B=by(j);
            if(alg==-1) {
                CK(aclnnMatmul(ws,bytes[j],ex[j],stream));
                continue;
            }
            if(alg==2) {
                int na=(j==0||fresh||fixed==2)?nn:0;
                int nb=(j==0||fresh||fixed==1)?nn:0;
                if(na||nb) {
                    CK(ACLRT_LAUNCH_KERNEL(ar_pack)(2*d.cores,stream,A,B,p,q,na,nb,n,n,d.bm,d.bn,
                        d.depth,d.layout,alg,d.chunk,0,d.a,d.inv,0,0,nullptr));
                }
                A=p;B=q;
            }
            CK(ACLRT_LAUNCH_KERNEL(ar_cube)(d.cores,stream,A,B,c,n,n,n,1,0,alg,d.bm,d.bn,
                     d.layout,d.depth,d.stages,d.group,d.sw+4*d.style,0,n,0,n));
        }
        CK(aclrtRecordEvent(ev[1],stream));
        CK(aclrtSynchronizeStream(stream));
        float ms=0;
        CK(aclrtEventElapsedTime(&ms,ev[0],ev[1]));
        if(i>=0) out[i]=ms*1000./repeats;
    }
    if(alg==-1) {
        for(int j=0;j<repeats;j++) {
            CK(aclDestroyAclOpExecutor(ex[j]));
            aclDestroyTensor(a[j]);aclDestroyTensor(b[j]);aclDestroyTensor(z[j]);
        }
        if(ws) release_gm(ws);
    }
}
