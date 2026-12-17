// Store groups of 16 rows. The four copies cover disjoint 512-byte fractals.
    template<class U>
    __aicore__ inline void save_left(GlobalTensor<U> dest,LocalTensor<U> t,
                              int unit,int offset,int r,int rows) {
        // U is either uint16_t or half, including the bit view of a float pair.
        for(int j=0;j<4;++j) {
            int to=offset + (r/16*4+j)*256;
            DataCopy(dest[to],t[unit+j*rows*16],DataCopyParams{(uint16_t)(rows/16),16,0,48});
        }
    }
    template<class U>
    __aicore__ inline void turn(LocalTensor<U> target,LocalTensor<U> source,int rows,int tw) {
        // One repeat consumes a 16xC0 source block. The b32 results are two
        // adjacent groups of eight columns split between the high and low K.
        const int C0=32/sizeof(U);
        for(int r=0;r<rows;r+=16) {
            LocalTensor<U> to[16],from[16];
#pragma unroll
            for(int j=0;j<16;++j) {
                from[j]=source[(r+j)*tw];
                if constexpr(sizeof(U)==2) to[j]=target[r*tw+j*16];
                else to[j]=target[r*tw+(j%2)*8*tw+(j/2)*8];
            }
            TransDataTo5HDParams ctl{false,false,(uint8_t)(tw/C0),(uint16_t)C0,1};
            TransDataTo5HD<U>(to,from,ctl);
        }
    }
