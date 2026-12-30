/* Partition the 2800 CPU rows evenly, then the 400 GPU candidates.
 * Called only for 1440x3200 offscreen jobs. No barrier or GPU wait here. */
struct ManetSpan34 { int32_t lo,hi; };
static unsigned manetPlan34(unsigned group,unsigned share,unsigned workers,ManetSpan34 out[3])
{
    if(group>28 || !workers || workers>8 || share>=workers)return 0;
    int32_t first=(int32_t)group*100;
    int32_t a=(int32_t)(2800*share/workers);
    int32_t b=(int32_t)(2800*(share+1)/workers);
    unsigned n=0;
    if(a<first)out[n++]={a,b<first?b:first};
    if(b>first)out[n++]={(a>first?a:first)+400,b+400};
    out[n++]={first+(int32_t)(400*share/workers),first+(int32_t)(400*(share+1)/workers)};
    return n;
}
