/* Keep the same Q8 sampling phase. If the request lies close to the
 * lower edge of its backing store, include more preceding rows. */
struct c96_stat {unsigned shifted,gained,outside,phase,hit[2],uses[2],px[2];};
static struct c96_stat c96;
static int c96_plan(struct za_strip *strip,const struct z22_view *v,unsigned n){
    int reason=za_plan(strip,v,n);
    if(reason || strip->io.rows>=ZA_ROWS-1)return reason;
    double step=(double)v->key.dx*v->inv/256.;
    if(step>=255.99 && step<=256.01)step=256.;
    unsigned prior=strip->io.rows;
    struct za_strip best=*strip;
    unsigned shift=ZA_ROWS-prior;
    for(unsigned i=0;i<4 && shift;i++,shift/=2){
        unsigned delta=(unsigned)(step*shift+0.5);
        if(!delta || delta>v->qy)continue;
        struct z22_view probe=*v;
        probe.qy-=delta;
        struct za_strip next={.io={.input=strip->io.input,.output=strip->io.output,.tag=strip->io.tag}};
        if(za_plan(&next,&probe,n) || next.io.rows<=best.io.rows ||
           next.io.pitch*next.io.height>C82_INPUT || za_line(&next,v->qy)<0)continue;
        /* Do not trade away the previous tail, even when fractional
         * endpoint rounding shifts the last texel on this hardware. */
        unsigned last=strip->io.rows-1;
        int end=strip->top*256+(int)z22_axis(last,strip->io.rows,strip->io.y0,strip->io.y1,strip->io.height);
        if(end<0 || za_line(&next,(unsigned)end)<0)continue;
        best=next;
        if(best.io.rows==ZA_ROWS)break;
    }
    if(best.io.rows>prior){c96.shifted++;c96.gained+=best.io.rows-prior;*strip=best;}
    return 0;
}
static void c96_dump(void){
    say("manet-z96: shifted=%u gained=%u outside=%u phase=%u hit0=%u uses0=%u px0=%u hit1=%u uses1=%u px1=%u\n",
        c96.shifted,c96.gained,c96.outside,c96.phase,c96.hit[0],c96.uses[0],c96.px[0],c96.hit[1],c96.uses[1],c96.px[1]);
}
