"""Single in-flight GPU command, two output slots and an immutable CPU inbox."""
from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'manet-var53b5y.h'
s=p.read_text()
def sub(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
sub('324u*4096u','468u*4096u')
sub('page>=324','page>=468')
sub('i<324;i++','i<468;i++')
sub('        if(p[i]!=want',"""        /* 356..359 and 504..511 stay unmapped. */
        if(i>=1536+360 && i<1536+504)want=y5_pa(i-1536-36)|0xe43;
        if(p[i]!=want""")
sub('    p[1]=y5_pa(1)|3;',"""    for(unsigned i=0;i<144;i++)p[1536+360+i]=y5_pa(324+i)|0xe43;
    p[1]=y5_pa(1)|3;""")
sub('leaves=308','leaves=452')
p.write_text(s)

p=d/'manet-var53c23-batches.h'
s=p.read_text()
sub('static bool c29_post(', 'static bool c33_kick(')
sub('    c29_emulate(gx,c53_result,ring,from,pos,seq);\n#endif\n    for(unsigned n=0;n<2000;n++){',"""    c29_emulate(gx,c53_result,ring,from,pos,seq);
#endif
    return true;
}
static bool c33_wait(struct b5f_state *a,unsigned pos,unsigned seq)
{
    volatile uint32_t *gx=x5_gx;
    for(unsigned n=0;n<2000;n++){""")
sub('static bool c29_run(',r"""struct c33_task {
    uint64_t start,kick;
    unsigned pos,index;
};
static bool c33_start(struct b5f_state *a,uint32_t *ring,volatile uint32_t *src,
                      unsigned from,unsigned index,unsigned tile,struct c33_task *t)
{
    t->start=c22_now();
    t->index=index;t->pos=from+75;
    for(unsigned y=0;y<56;y++){
        if(index)memcpy((void *)(src+832*y),c24.ref[56*tile+y],3312);
        else for(unsigned x=0;x<828;x++)src[832*y+x]=c29_pattern(x,y);
        for(unsigned x=828;x<832;x++)src[832*y+x]=0xa5000000u+832*y+x;
    }
    c30_sync(src,56*832);
    c29_cmd(ring+from);
    if(tile&1)ring[from+31]=0x61168000u;
    t->kick=c22_now();
    return c33_kick(a,ring,from,from+70,0x2900+index);
}
static bool c29_run(""")
sub('    c30_sync(src,49152);c30_sync(output,147456);',"""    volatile uint32_t *slots[2]={output,output+147456};
    for(unsigned i=0;i<147456;i++)slots[1][i]=0xd3000000u+i;
    c30_sync(src,49152);c30_sync(output,2*147456);""")
a=s.index('        for(unsigned tile=0;tile<(b?4u:1u);tile++){')
z=s.index('        unsigned guard=',a)
s=s[:a]+"""        struct c33_task tasks[4];
        if(!c33_start(a,ring,src,pos,b?1+(b-1)*4:0,0,&tasks[0]))goto fail32;
        for(unsigned tile=0;tile<(b?4u:1u);tile++){
        const struct c33_task *task=&tasks[tile];
        unsigned index=task->index;
        uint64_t start=task->start,kick=task->kick;
        pos=task->pos;
        if(!c33_wait(a,pos,0x2900+index))goto fail32;
        uint64_t retired=c22_now();
        output=slots[tile&1];
"""+s[z:]
sub('        for(unsigned i=144000;i<147456;i++)guard+=output[i]!=0xd3000000u+i;','')
sub('        unsigned saved=0;',r"""        /* Only a retired source may be replaced. No writes into the
         * current output until validation and publication have completed. */
        bool ahead=b && tile<3;
        if(ahead && !c33_start(a,ring,src,pos,index+1,tile+1,&tasks[tile+1]))goto fail32;
        uint64_t begin=c22_now();
        unsigned before=ahead?c53_result[193]:0;
        c30_sync(output,147456);
        for(unsigned i=144000;i<147456;i++)guard+=output[i]!=0xd3000000u+i;
        if(guard){
            if(ahead)(void)c33_wait(a,pos+75,0x2901+index);
            hakios_say("manet-gpu: c33 guard_fail=%u\n",guard);
            goto fail32;
        }
        unsigned saved=0;""")
sub('mix[x]=c29_mix(src[832*k+x],src[832*(k+1)+x],at&255);',"""mix[x]=b?c29_mix(c24.ref[56*tile+k][x],c24.ref[56*tile+k+1][x],at&255):
                    c29_mix(src[832*k+x],src[832*(k+1)+x],at&255);""")
sub('varied+=cpu!=src[0];','varied+=cpu!=(b?c24.ref[56*tile][0]:src[0]);')
sub('        total+=valid;',"""        unsigned after=ahead?c53_result[193]:0;
        total+=valid;""")
sub('        hakios_say("manet-gpu: c32 tile=',r"""        hakios_say("manet-gpu: c33 id=%u slot=%u kick=%llu retired=%llu begin=%llu before=%u after=%u\n",
            index,tile&1,(unsigned long long)kick,(unsigned long long)retired,
            (unsigned long long)begin,before,after);
        hakios_say("manet-gpu: c32 tile=""")
sub('(checked-retired)','(checked-begin)')
sub('if(!c29_post(a,ring,pos,377,0x29ff))','if(!c33_kick(a,ring,pos,377,0x29ff) || !c33_wait(a,382,0x29ff))')
p.write_text(s)
