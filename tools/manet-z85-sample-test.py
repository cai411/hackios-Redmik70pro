"""Run sampled mask/texture and over packets on one simulated ring."""
from pathlib import Path
path=Path(__file__).with_name('manet-z85-integration.py')
src=path.read_text()
def edit(old,new):
    global src
    assert src.count(old)==1,old
    src=src.replace(old,new)
edit("edit('ca23_done==6'",r'''
edit("int submit(struct ca23_req *r){",r"""
int submit78(struct ca22_req *user){
    assert(ca22_valid(user));reference=*user;
    struct ca22_req job=*user;
    memcpy(src22,(void*)(uintptr_t)job.input,4*job.pitch*job.height);
    job.input=(uintptr_t)src22;job.output=(uintptr_t)out22;
    active=1;over23=0;int rc=manet_ca22_submit(&job);active=0;
    assert(rc && !ca22_state);
    memcpy((void*)(uintptr_t)user->output,out22,4*job.rows*CA22_PITCH);
    user->seq=job.seq;user->fence=job.fence;return 0;
}
int submit(struct ca23_req *r){""")
edit('!ca22_submitted && ca23_done','ca22_submitted==4 && ca22_done==4 && ca23_done')
edit('ca23_done==6' ''')
edit('    if(k!=_IOWR', '''    extern int submit78(void *);
    if(k==_IOWR('H',50,struct ca22_req))return submit78(p);
    if(k!=_IOWR''')
edit('#import "manet-z31-abi.h"','#include "manet-z22-abi.h"\n#import "manet-z31-abi.h"')
edit("static uint32_t dispatch72(",r"""static unsigned reference_calls78;
static void reference78(const uint8_t *sd,unsigned n,uint32_t *d,unsigned flags){
    reference_calls78++;
    for(unsigned i=0;i<n;i++){
        unsigned a=(i%64)*2,b=((i+1)%64)*2;
        d[i]=((a+b+1)>>1)*0x01010101u;
    }
}
static uint32_t dispatch72(""")
edit('    fill(828,1792);\n    fault=1;assert""")',r'''    for(unsigned m=0;m<2;m++){
        uint8_t desc78[128]={0},info78[64]={0};
        uint32_t vec[4]={0,0,0,0x3f800000},step78[4]={0};
        uint8_t *info=info78,*src78=(uint8_t *)top,*v78=(uint8_t *)vec,*s78=(uint8_t *)step78;
        unsigned w=m?160:288,h=80,n=m?128:256,k=m?3:1;
        uint64_t stride=w*(m?1:4);
        unsigned bounds78[]={w,h,(w<<16)-1,(h<<16)-1},pos78[]={65536,65536,12*65536+32768,0};
        memcpy(desc78,&info,8);memcpy(desc78+16,&v78,8);memcpy(desc78+24,&s78,8);
        desc78[48]=5;memcpy(desc78+52,pos78,16);
        memcpy(desc78+92,vec+3,4);memcpy(desc78+96,vec+3,4);
        memcpy(info,&src78,8);memcpy(info+16,&stride,8);memcpy(info+24,bounds78,16);
        for(unsigned y=0;y<h;y++)for(unsigned x=0;x<w;x++){
            if(m)src78[y*w+x]=(x%64)*2;else top[y*w+x]=(x%64)*2*0x01010101u;
        }
        stamp+=500000;c76_held=4;c24_touch_until=0;zc_group=2;
        for(unsigned pass=0;pass<3;pass++)assert(!c78_sample(k,reference78,desc78,n,out,0) && !pending);
        assert(!c78_sample(k,reference78,desc78,n,out,0) && pending && c23_gate);
        assert(!c78_sample(k,reference78,desc78,n,out,0));
        pending(c78_lanes+m);pending=NULL;
        assert(!c23_gate && c78_lanes[m].ready);
        assert(c78_sample(k,reference78,desc78,n,out,0) && reference_calls78==m+1);
        memset(out,0x7f,4*n);
        assert(c78_sample(k,reference78,desc78,n,out,0) && reference_calls78==m+1);
        for(unsigned x=0;x<n;x++)assert(out[x]==((x%64)+(x+1)%64)*0x01010101u);
        src78[stride*12+25]^=1;
        assert(!c78_sample(k,reference78,desc78,n,out,0) && c78_stats[4][m].stale);
        src78[stride*12+25]^=1;
        assert(!c78_sample(k,reference78,desc78,n,(uint32_t *)src78,0));
        assert(c78_stats[4][m].filtered==n && !c78_stats[4][m].diff);
        struct c78_lane *lane=c78_lanes+m;
        uint32_t *saved=lane->result+12*CA22_PITCH+lane->strip.off;
        assert(saved[8]==out[8]);
        uint32_t trial79[64]={0},ref79[64]={0};
        trial79[2]=1;trial79[51]=2;
        assert(!c79_repair(trial79,ref79,64) && trial79[2] && trial79[51]==2);
        trial79[51]=1;
        assert(c79_repair(trial79,ref79,64)==2 && !memcmp(trial79,ref79,sizeof(ref79)));
        for(unsigned i=0;i<20;i++)trial79[i]=1;
        assert(!c79_repair(trial79,ref79,64) && trial79[0]);
        /* A second width must not evict the old strip. Both use the
         * same physical queue, but must have disjoint snapshot storage. */
        unsigned n2=n-16;
        stamp+=250000;
        for(unsigned pass=0;pass<3;pass++)assert(!c78_sample(k,reference78,desc78,n2,out,0) && !pending);
        assert(!c78_sample(k,reference78,desc78,n2,out,0) && pending && c23_gate);
        assert(!c78_sample(k,reference78,desc78,n,out,0));
        struct c78_lane *second=lane+2;
        assert(second->image==lane->result+ZA_ROWS*CA22_PITCH);
        pending(second);pending=NULL;
        assert(second->ready && lane->ready && !lane->lock && !c23_gate);
        assert(c78_sample(k,reference78,desc78,n2,out,0));
        unsigned at82=reference_calls78;
        for(unsigned j=0;j<6;j++){
            unsigned len=j%2?n:n2;
            memset(out,0x7f,n*4);
            assert(c78_sample(k,reference78,desc78,len,out,0) && at82==reference_calls78);
            for(unsigned i=0;i<len;i++)assert(out[i]==((i%64)+(i+1)%64)*0x01010101u);
            if(len<n)assert(out[len]==0x7f7f7f7f);
        }
        assert(c82_reuses[4][m]==3 && c82_px[4][m]==3*n && c78_stats[4][m].submitted==2);
        src78[stride*12+25]^=1;
        assert(!c78_sample(k,reference78,desc78,n,out,0) && !pending);
        assert(!c78_sample(k,reference78,desc78,n2,out,0) && !pending);
        src78[stride*12+25]^=1;
        reference_calls78--;
        puts("PASS retained strip after second width, lock, exact alternating outputs, both stale sources");
        saved[8]^=1;
        lane->checks=255;
        assert(c78_sample(k,reference78,desc78,n,out,0));
        assert(c78_stats[4][m].diff==1 && out[8]!=saved[8]);
        assert(!c78_sample(k,reference78,desc78,n,out,0));
        assert(c78_sample(k,reference78,desc78,n2,out,0) && reference_calls78==m+2);
        reference_calls78--;
        assert(!c78_sample(k,reference78,desc78,829,out,0));
        c76_held=3;
        assert(!c78_sample(k,reference78,desc78,n,out,0));
        puts("PASS changed GPU sample rejected, phase and output limit");
        c76_held=0;
    }
    puts("PASS CA22 A8 and BGRA fractional filtering, exact audit and reuse, source mutation, alias, shared sequence");
    fill(828,1792);
    fault=1;assert""")''')
exec(compile(src,str(path),'exec'),dict(__file__=str(path)))
