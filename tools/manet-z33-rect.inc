/* Intersect 16-pixel coverage across consecutive rows, with no padding
 * or guessed pixels. Only access owned samples with all 16 bits set. */
static unsigned c33_sparse,c33_candidates,c33_overlap,c33_area,c33_opaque,c33_decline;
static unsigned c33_choose(unsigned *left,unsigned *top,unsigned *width,unsigned *height){
    unsigned heights[52]={0},best=0;
    unsigned lo=(c32_l+15)/16,hi=c32_r/16;
    for(unsigned y=c32_t;y<c32_b;y++){
        unsigned start[52],level[52],depth=0;
        for(unsigned j=lo;j<=hi;j++){
            unsigned pos=y*828+j*16,shift=pos&63;
            uint64_t mask=0;
            if(j<hi){
                mask=c32_work.marks[pos>>6]>>shift;
                if(shift>48)mask|=c32_work.marks[(pos>>6)+1]<<(64-shift);
            }
            unsigned h=heights[j]=(mask&65535u)==65535u?heights[j]+1:0;
            unsigned x=j;
            while(depth && level[depth-1]>h){
                --depth;x=start[depth];
                unsigned rows=level[depth],area=(j-x)*16*rows;
                if(rows>=2 && area>best){
                    *left=x*16;*top=y+1-rows;*width=(j-x)*16;*height=rows;best=area;
                }
            }
            if(h && (!depth || h>level[depth-1])){
                start[depth]=x;level[depth++]=h;
            }
        }
    }
    return best;
}
static void c33_dump(void){
    say("manet-z33: sparse=%u candidates=%u overlap=%u area=%u opaque=%u declined=%u\n",
        ZB_GET(c33_sparse),ZB_GET(c33_candidates),ZB_GET(c33_overlap),ZB_GET(c33_area),
        ZB_GET(c33_opaque),ZB_GET(c33_decline));
}
