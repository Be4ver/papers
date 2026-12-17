from pathlib import Path
p=Path('tmp/p14src')
p.mkdir(exist_ok=True,parents=True)
def write(file,details):
    x=(Path('src')/file).read_text()
    for a,b in details:
        assert x.count(a)==1,(file,a,x.count(a))
        x=x.replace(a,b)
    (p/file).write_text(x)
write('host.cpp',[
    ('static aclrtEvent ev[2];','''static aclrtEvent ev[2];
static aclrtEvent stamps[42];
static double group_us[2];
extern "C" void epoch_time(double *out){out[0]=group_us[0];out[1]=group_us[1];}'''),
    ('for(auto &e:ev) CK(aclrtCreateEvent(&e));','''for(auto &e:ev) CK(aclrtCreateEvent(&e));
    for(auto &e:stamps) CK(aclrtCreateEvent(&e));'''),
    ('for(auto e:ev) CK(aclrtDestroyEvent(e));','''for(auto e:ev) CK(aclrtDestroyEvent(e));
    for(auto e:stamps) CK(aclrtDestroyEvent(e));''')])
write('host_v2.inc',[
    ('    for(int s=-nw;s<reps;s++) {','''    const bool queued=pa==88&&!protect;
    if(queued && (reps<1||reps>41||pb<1||pb>2||stripe||scope>1||alg>3)) std::abort();
    group_us[0]=group_us[1]=-1.;
    Clock::time_point t_begin;
    for(int s=-nw;s<reps;s++) {'''),
    ('        } else CK(aclrtRecordEvent(ev[0],stream));','''        } else if(queued) {
            if(s==0)t_begin=Clock::now();
            if(s==0||(pb==1&&s>0)) CK(aclrtRecordEvent(stamps[s],stream));
        } else CK(aclrtRecordEvent(ev[0],stream));'''),
    ('        else CK(aclrtRecordEvent(ev[1],stream));','''        else if(queued) {
            if(s+1<reps)continue;
            CK(aclrtRecordEvent(stamps[reps],stream));
            CK(aclrtSynchronizeStream(stream));
            group_us[1]=std::chrono::duration<double,std::micro>(Clock::now()-t_begin).count();
            float total=0;
            CK(aclrtEventElapsedTime(&total,stamps[0],stamps[reps]));
            group_us[0]=total*1000.;
            if(pb==1){
                for(int i=0;i<reps;i++){
                    float ms=0;
                    CK(aclrtEventElapsedTime(&ms,stamps[i],stamps[i+1]));
                    times[i]=ms*1000.;
                }
            } else {
                std::fill(times,times+reps,-1.);
                times[0]=group_us[0];
            }
            continue;
        } else CK(aclrtRecordEvent(ev[1],stream));''')])
