#pragma once
// Two rounded FP32 additions. Inputs u, v, r are private VECIN tensors.
__aicore__ inline void sum24(LocalTensor<float> w, LocalTensor<float> u,
    LocalTensor<float> v, LocalTensor<float> r, int chunk, int op,
    float scale, float sx, float sy, bool protect) {
    Muls(v,v,scale,chunk);
    Muls(r,r,scale,chunk);
    PipeBarrier<PIPE_V>();
    if(op==0) {
        Add(v,v,r,chunk);
        PipeBarrier<PIPE_V>();
        Add(w,u,v,chunk);
    } else {
        Add(u,u,v,chunk);
        PipeBarrier<PIPE_V>();
        Add(w,u,r,chunk);
    }
    if(protect) {
        PipeBarrier<PIPE_V>();
        Muls(w,w,sx,chunk);
        if(sy!=1.f) {
            PipeBarrier<PIPE_V>();
            Muls(w,w,sy,chunk);
        }
    }
}
