#pragma once
// Physical K group L: single [D], dual [Q:D,P:D]. Each input element is read
// once. An A row is split into the two adjacent halves of a physical group.
class PackV2 {
    TQue<TPosition::VECIN,2> input;
    TQue<TPosition::VECOUT,2> output;
    TBuf<TPosition::VECCALC> work,inter;
    int K,N,BM,BN,depth_,D,layout,alg_,chunk,route;
    float a,inv;
    bool native;
public:
    __aicore__ inline void init(TPipe &pipe,int k,int n,int bm,int bn,int depth,int layout_,int mode_,
                            int chunk_,int raw,float aa,float invb) {
        K=k;N=n;BM=bm;BN=bn;depth_=depth;alg_=mode_;layout=layout_;
        D=mode_>=2?depth/2:depth;chunk=chunk_&65535;route=chunk_>>16;a=aa;inv=invb;native=raw;
        pipe.InitBuffer(input,2,8192*4);
        pipe.InitBuffer(output,2,8192*4);
        pipe.InitBuffer(work,8192*4);
        if(layout>=4) pipe.InitBuffer(inter,8192*4);
    }
    __aicore__ inline void run(GM_ADDR src,GM_ADDR dst,int elems,int begin,int lane,int lanes,bool right,float scale=1.f) {
        bool planes=alg_>=3;
        int mode=(alg_==4&&right)||(alg_==5&&!right)?1:alg_;
        const int L=planes?D:depth_;
        bool nz=layout==4||layout==(right?6:5);
        bool packed=layout>=4|| (right?(layout==1||layout==2):(layout==1||layout==3));
        if(!packed&&(native||mode==0)) return;
        const int iw=right?N:K,tw=right?BN:D,th=right?D:BM;
        int rows=min(chunk/tw,th);
        const int slices=th/rows;
        const int count=elems/(th*tw)*slices;
        const int cw=iw/tw;
        const int outper=th*tw*(mode==2?2:1);
        GlobalTensor<float> x,f;
        GlobalTensor<half> h;
        GlobalTensor<uint16_t> xh,uh;
        x.SetGlobalBuffer((__gm__ float*)src);
        xh.SetGlobalBuffer((__gm__ uint16_t*)src);
        uh.SetGlobalBuffer((__gm__ uint16_t*)dst);
        h.SetGlobalBuffer((__gm__ half*)dst);
        f.SetGlobalBuffer((__gm__ float*)dst);
        int len=rows*tw;
        for(int pos=lane;pos<count;pos+=lanes) {
            int block=pos/slices+begin/(th*tw),r=pos%slices*rows;
            if(route&(right?2:1)) {
                int cols=right?elems/(K*BN):K/D;
                int line=pos/cols;
                r=line%slices*rows;
                block=begin/(th*tw)+(right?(pos%cols)*(K/D)+line/slices:
                                      (line/slices)*(K/D)+pos%cols);
            }
            int p=block/(K/D),u=block%(K/D);
            int i=right?((p/(N/BN))*(K/D)+u):p;
            int j=right?(p%(N/BN)):u;
            int read=(i*th+r)*iw+j*tw;
            int pitch=packed?(right?BN:L):(right?N:(K/D)*L);
            int base=packed?block*outper+r*pitch:
                (right?(i*L+r)*N+j*tw:(i*th+r)*pitch+j*L);
            if(native||mode==0) {
                // UB copy with integral views, no FP16 or FP32 arithmetic.
                int mult=native?1:2;
                auto v=input.AllocTensor<uint16_t>();
                DataCopy(v,xh[read*mult],DataCopyParams{(uint16_t)rows,(uint16_t)(tw*mult/16),(uint16_t)((iw-tw)*mult/16),0});
                input.EnQue(v);
                v=input.DeQue<uint16_t>();
                auto t=output.AllocTensor<uint16_t>();
                if(nz) {
                    int blocks=tw*mult/16;
                    for(int j=0;j<blocks;j++)
                        DataCopy(t[j*rows*16],v[j*16],DataCopyParams{(uint16_t)rows,1,(uint16_t)(blocks-1),0});
                } else DataCopy(t,v,len*mult);
                input.FreeTensor(v);
                output.EnQue(t);
                t=output.DeQue<uint16_t>();
                if(nz) DataCopy(uh[block*outper*mult+r*16],t,DataCopyParams{(uint16_t)(tw*mult/16),(uint16_t)rows,0,(uint16_t)(th-rows)});
                else DataCopy(uh[base*mult],t,len*mult);
                output.FreeTensor(t);
                continue;
            }
            auto v=input.AllocTensor<float>();
            DataCopy(v,x[read],DataCopyParams{(uint16_t)rows,(uint16_t)(tw/8),(uint16_t)((iw-tw)/8),0});
            input.EnQue(v);
            v=input.DeQue<float>();
            if(scale!=1.f) {
                Muls(v,v,scale,len);
                PipeBarrier<PIPE_V>();
            }
            auto target=output.AllocTensor<half>();
            auto y=target;
            if(nz) y=inter.Get<half>();
            auto t=work.Get<float>();
            if(mode==2) {
                Muls(t,v,a,len);
                PipeBarrier<PIPE_V>();
                Cast(y,t,RoundMode::CAST_RINT,len);
            } else Cast(y,v,RoundMode::CAST_RINT,len);
            if(mode>=2) {
                PipeBarrier<PIPE_V>();
                Cast(t,y,RoundMode::CAST_NONE,len);
                PipeBarrier<PIPE_V>();
                if(mode==6) {
                    Sub(v,v,t,len);
                    PipeBarrier<PIPE_V>();
                    Muls(v,v,64.0f,len);
                    PipeBarrier<PIPE_V>();
                    Add(t,t,v,len);
                    PipeBarrier<PIPE_V>();
                } else if(mode==2&&(route&4)) {
                    // Only enabled for a=127/128. a times a finite half is
                    // exactly representable as a binary32 before subtraction.
                    Axpy(v,t,-a,len);
                    PipeBarrier<PIPE_V>();
                    Muls(t,v,inv,len);
                    PipeBarrier<PIPE_V>();
                } else {
                    if(mode==2) {
                        Muls(t,t,a,len);
                        PipeBarrier<PIPE_V>();
                    }
                    Sub(t,v,t,len);
                    PipeBarrier<PIPE_V>();
                    if(mode==2||mode==7) {
                        Muls(t,t,inv,len);
                        PipeBarrier<PIPE_V>();
                    }
                }
                Cast(y[len],t,RoundMode::CAST_RINT,len);
            }
            input.FreeTensor(v);
            if(nz) {
                PipeBarrier<PIPE_V>();
                int blocks=tw/16;
                for(int b=0;b<blocks;b++) {
                    DataCopy(target[b*rows*16],y[b*16],DataCopyParams{(uint16_t)rows,1,(uint16_t)(blocks-1),0});
                    if(mode>=2)
                        DataCopy(target[len+b*rows*16],y[len+b*16],DataCopyParams{(uint16_t)rows,1,(uint16_t)(blocks-1),0});
                }
                PipeBarrier<PIPE_V>();
            }
            output.EnQue(target);
            y=output.DeQue<half>();
            if(nz) {
                int hstep=right?L:BM;
                int idx=block*outper+r*16;
                DataCopyParams ns{(uint16_t)(tw/16),(uint16_t)rows,0,(uint16_t)(hstep-rows)};
                if(mode>=2) {
                    DataCopy(h[idx],y[len],ns);
                    idx+=planes?elems:(right?D*16:BM*D);
                }
                DataCopy(h[idx],y,ns);
                output.FreeTensor(y);
                continue;
            }
            DataCopyParams c{(uint16_t)rows,(uint16_t)(tw/16),0,(uint16_t)((pitch-tw)/16)};
            if(mode>=2) {
                DataCopy(h[base],y[len],c);
                base+=planes?elems:(right?D*pitch:D);
            }
            DataCopy(h[base],y,c);
            output.FreeTensor(y);
        }
    }
};
