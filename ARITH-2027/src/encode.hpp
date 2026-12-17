#pragma once
// Each call covers a contiguous subrange of one planar matrix.
class Encoder {
    TQue<TPosition::VECIN,2> input;
    TQue<TPosition::VECOUT,2> output;
    TBuf<TPosition::VECCALC> work;
public:
    __aicore__ inline void init(TPipe &pipe) {
        pipe.InitBuffer(input,2,8192*4);
        pipe.InitBuffer(output,2,8192*4);
        pipe.InitBuffer(work,8192*4);
    }
    __aicore__ inline void run(GM_ADDR src,GM_ADDR dst,int plane,int start,int size,
                            int lane,int count,int mode,float a,float inv,int chunk,int width=0,bool right=false) {
        GlobalTensor<float> x;
        GlobalTensor<half> y;
        x.SetGlobalBuffer((__gm__ float*)src+start);
        y.SetGlobalBuffer((__gm__ half*)dst+start*(width&&mode>=2?2:1));
        for(int s=lane*chunk;s<size;s+=count*chunk) {
            int len=min(size-s,chunk);
            auto v=input.AllocTensor<float>();
            int idx=s;
            if(width>0) {
                const int block=s/16384, off=s%16384;
                const int row=right?block%(size/width/128):block/(width/128);
                const int col=right?block/(size/width/128):block%(width/128);
                DataCopy(v,x[(row*128+off/128)*width+col*128],
                         DataCopyParams{(uint16_t)(len/128),16,(uint16_t)((width-128)/8),0});
                idx=block*16384*(mode>=2?2:1)+off;
            } else DataCopy(v,x[s],len);
            input.EnQue(v);
            v=input.DeQue<float>();
            if(mode==0) {
                auto raw=output.AllocTensor<float>();
                Adds(raw,v,0.0f,len);
                input.FreeTensor(v);
                output.EnQue(raw);
                raw=output.DeQue<float>();
                GlobalTensor<float> copy;
                copy.SetGlobalBuffer((__gm__ float*)dst);
                DataCopy(copy[idx],raw,len);
                output.FreeTensor(raw);
                continue;
            }
            auto h=output.AllocTensor<half>();
            auto t=work.Get<float>();
            if(mode==2) {
                Muls(t,v,a,len);
                PipeBarrier<PIPE_V>();
                Cast(h,t,RoundMode::CAST_RINT,len);
            } else Cast(h,v,RoundMode::CAST_RINT,len);
            if(mode!=1) {
                PipeBarrier<PIPE_V>();
                Cast(t,h,RoundMode::CAST_NONE,len);
                PipeBarrier<PIPE_V>();
                if(mode==2) {
                    Muls(t,t,a,len);
                    PipeBarrier<PIPE_V>();
                }
                Sub(t,v,t,len);
                PipeBarrier<PIPE_V>();
                if(mode==2) {
                    Muls(t,t,inv,len);
                    PipeBarrier<PIPE_V>();
                }
                Cast(h[len],t,RoundMode::CAST_RINT,len);
            }
            input.FreeTensor(v);
            output.EnQue(h);
            h=output.DeQue<half>();
            // Negative width means actual ND [P | Q], with chunk dividing K.
            if(width<0) idx=s+s/(-width)*(-width);
            DataCopy(y[idx],h,len);
            if(mode!=1) DataCopy(y[(width<0?-width:(width?16384:plane))+idx],h[len],len);
            output.FreeTensor(h);
        }
    }
};
