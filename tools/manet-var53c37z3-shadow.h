/* z3: compare a bounded set of horizontal rectangles with z2 on the exact
 * same immutable row. Only the private z2 surfaces are used. */
#define z2_run z3_points
#include "manet-var53c37z2-shadow.h"
#undef z2_run
#if defined(B53_HOST) && !defined(Z2_TEST)
static bool z2_run(struct b5f_state *a,uint32_t *ring,unsigned *head,
                   volatile uint32_t *src,volatile uint32_t *out)
{
    return z3_points(a,ring,head,src,out);
}
#else
struct z3_rect {
    unsigned first,last,left,right,y,error;
};
enum { Z3_LIMIT=8, Z3_REPEATS=7 };
struct z3_plan {
    struct z3_rect rect[Z3_LIMIT];
    unsigned count,singles,error,edges;
    unsigned column[2];
};

/* Q8 inclusive source endpoints L,R. Center j is
 * L-128+(2*j+1)*(R-L+256)/(2*n). Fit in integer arithmetic and check
 * all n samples, not just the endpoints. Max numerator < 2^27. */
static bool z3_fit(const uint32_t *uv,unsigned first,unsigned n,struct z3_rect *rect)
{
    unsigned last=first+n-1, y=uv[first]>>16;
    int x0=uv[first]&65535u,x1=uv[last]&65535u;
    if(n==1){
        *rect=(struct z3_rect){first,last,(unsigned)x0,(unsigned)x0,y,0};
        return true;
    }
    if(x1<=x0 || (uv[last]>>16)!=y)return false;
    int half=(x1-x0+(int)n-1)/(2*((int)n-1));
    int l0=x0+128-half,r0=x1-128+half;
    int best=2*(int)n+1,bestSum=0,bl=0,br=0;
    for(int l=l0-1;l<=l0+1;l++)for(int r=r0-1;r<=r0+1;r++){
        if(l<0 || r<l || r>(int)((Z2_W-1)*256))continue;
        int worst=0,sum=0;
        for(unsigned j=0;j<n;j++){
            uint32_t v=uv[first+j];
            if((v>>16)!=y || (j && v<uv[first+j-1]))return false;
            int d=2*(int)n*(l-128-(int)(v&65535u))+(2*(int)j+1)*(r-l+256);
            if(d<0)d=-d;
            if(d>worst)worst=d;
            if(worst>best)break;
            sum+=d;
        }
        if(worst<best || (worst==best && sum<bestSum)){
            best=worst;bestSum=sum;bl=l;br=r;
        }
    }
    if(best>2*(int)n)return false;
    *rect=(struct z3_rect){first,last,(unsigned)bl,(unsigned)br,y,
        ((unsigned)best*1000+2*n-1)/(2*n)};
    return true;
}
static bool z3_make(const struct z2_row *r,struct z3_plan *p)
{
    memset(p,0,sizeof(*p));
    for(unsigned i=0;i<Z2_N;i++)if(!z2_valid(r->uv[i]))return false;
    unsigned first=0;
    unsigned prefix=1,suffix=1;
    while(prefix<Z2_N && r->uv[prefix]==r->uv[0])prefix++;
    while(suffix<Z2_N && r->uv[Z2_N-1-suffix]==r->uv[Z2_N-1])suffix++;
    if(prefix<2 || (r->uv[0]&255))prefix=0;
    if(suffix<2 || (r->uv[Z2_N-1]&255) || prefix==Z2_N)suffix=0;
    while(first<Z2_N){
        if(p->count==Z3_LIMIT)return false; /* z2 already completed */
        struct z3_rect *rect=p->rect+p->count;
        unsigned n;
        if((!first && prefix) || first==Z2_N-suffix){
            /* Clamp plateaus: repeat their exact integer column in four
             * spare pitch texels. Keep vertical interpolation on the GPU. */
            n=!first?prefix:suffix;
            unsigned edge=p->edges++,x=Z2_W+4*edge+1;
            p->column[edge]=(r->uv[first]&65535u)>>8;
            *rect=(struct z3_rect){first,first+n-1,x<<8,(x+1)<<8,r->uv[first]>>16,0};
        }else{
            n=Z2_N-first-suffix;
            while(!z3_fit(r->uv,first,n,rect))n/=2;
        }
        p->count++;
        p->singles+=n==1;
        if(rect->error>p->error)p->error=rect->error;
        first+=n;
    }
    return true;
}

static unsigned z3_delta(uint32_t v,uint32_t w)
{
    unsigned err=0;
    for(unsigned j=0;j<32;j+=8){
        unsigned x=(v>>j)&255u,y=(w>>j)&255u;
        unsigned d=x>y?x-y:y-x;
        if(d>err)err=d;
    }
    return err;
}
static bool z3_submit(struct b5f_state *a,uint32_t *ring,unsigned *head,
                      const struct z3_plan *plan,unsigned id,unsigned *wraps)
{
    unsigned pos=*head,words=72*plan->count;
    if(pos<382 || pos>=8190 || !plan->count || plan->count>Z3_LIMIT)return false;
    if(pos+words+5>8187){
        /* Only reached after a completed fence. */
        ring[pos]=c53_pkt(0x10,8191-pos);
        memset(ring+pos+1,0,(8191-pos)*4);
        ring[0]=c53_pkt(0x10,376);
        memset(ring+1,0,376*4);
        if(!c33_kick(a,ring,pos,377,0x3e10+id) || !c33_wait(a,382,0x3e10+id))return false;
        pos=382;
        (*wraps)++;
    }
    for(unsigned j=0;j<plan->count;j++){
        const struct z3_rect *v=plan->rect+j;
        uint32_t *p=ring+pos+j*72;
        c29_cmd(p);
        p[14]=0;
        p[31]=0x610d4000u;
        p[34]=Z2_N/16;
        p[44]=(Z2_W+4*plan->edges)|(Z2_H<<15);
        p[45]=0x610a0000u;
        p[47]=(256u*4u)<<3;
        p[49]=v->left;p[50]=v->right;
        p[51]=p[52]=v->y;
        p[54]=v->first;p[56]=v->last;
        p[70]=p[13];p[71]=0;
    }
    if(!c33_kick(a,ring,pos,pos+words,0x3e00+id) ||
       !c33_wait(a,pos+words+5,0x3e00+id))return false;
    *head=pos+words+5;
    return true;
}
static bool z2_run(struct b5f_state *a,uint32_t *ring,unsigned *head,
                   volatile uint32_t *src,volatile uint32_t *out)
{
    /* The single kernel worker completes all z2 fences before reusing out. */
    if(!z3_points(a,ring,head,src,out))return false;
    if(__atomic_load_n(&manet_z2_state,__ATOMIC_ACQUIRE)!=3)return true;
    static uint32_t reference[Z2_N];
    for(unsigned i=0;i<Z2_N;i++)reference[i]=out[i];
    struct z3_plan plan;
    uint64_t begin=c22_now();
    if(!z3_make(&manet_z2_row,&plan)){
        hakios_say("manet-z3: fallback points=256 limit=8\n");
        return true;
    }
    if(plan.edges){
        for(unsigned j=0;j<plan.edges;j++)for(unsigned y=0;y<Z2_H;y++){
            uint32_t v=manet_z2_row.mask[y*Z2_W+plan.column[j]]*0x01010101u;
            for(unsigned k=0;k<4;k++)src[y*256+Z2_W+4*j+k]=v;
        }
        c30_sync(src,49152);
    }
    uint64_t planned=c22_now();
    hakios_say("manet-z3: edges count=%u col0=%u col1=%u\n",plan.edges,plan.column[0],plan.column[1]);
    hakios_say("manet-z3: plan rects=%u singles=%u max_q8_milli=%u plan_ns=%llu repeats=%u\n",
        plan.count,plan.singles,plan.error,(unsigned long long)(planned-begin),Z3_REPEATS);
    for(unsigned j=0;j<plan.count;j++){
        const struct z3_rect *v=plan.rect+j;
        hakios_say("manet-z3: rect id=%u first=%u last=%u left=%u right=%u y=%u err=%u\n",
            j,v->first,v->last,v->left,v->right,v->y,v->error);
    }
    bool pass=true;
    for(unsigned id=1;id<=Z3_REPEATS;id++){
        unsigned wraps=0;
        uint32_t mark=0xd3000000u|(id<<16);
        for(unsigned i=0;i<Z2_N+4096;i++)out[i]=mark^i;
        c30_sync(out,Z2_N+4096);
        uint64_t start=c22_now();
        if(!z3_submit(a,ring,head,&plan,id,&wraps)){
            hakios_say("manet-z3: failed id=%u head=%u\n",id,*head);
            __atomic_store_n(&manet_z2_state,4,__ATOMIC_RELEASE);
            return false;
        }
        uint64_t retired=c22_now();
        c30_sync(out,Z2_N+4096);
        c30_sync(src,49152);
        unsigned diff=0,bad=0,maxerr=0,guard=0,miss=0,pdiff=0,pmax=0;
        for(unsigned i=0;i<Z2_N;i++){
            uint32_t g=out[i],n=manet_z2_row.native[i];
            unsigned e=z3_delta(g,n),d=z3_delta(g,reference[i]);
            miss+=g==(mark^i);
            diff+=e!=0;pdiff+=d!=0;
            if(e>maxerr)maxerr=e;
            if(d>pmax)pmax=d;
            if(e>2)bad++;
            if(id==1 && (e>2 || d>2) && bad<=3 && pdiff<=8)
                hakios_say("manet-z3: mismatch i=%u uv=%#x native=%#x point=%#x rect=%#x\n",
                    i,manet_z2_row.uv[i],n,reference[i],g);
        }
        for(unsigned i=0;i<49152;i++){
            unsigned x=i%256,y=i/256;
            uint32_t expected=0xa5c30000u^i;
            if(y<Z2_H && x<Z2_W+4*plan.edges){
                unsigned col=x<Z2_W?x:plan.column[(x-Z2_W)/4];
                expected=manet_z2_row.mask[y*Z2_W+col]*0x01010101u;
            }
            guard+=src[i]!=expected;
        }
        for(unsigned i=Z2_N;i<Z2_N+4096;i++)guard+=out[i]!=(mark^i);
        hakios_say("manet-z3: run id=%u rects=%u batches=1 wraps=%u diff=%u bad=%u max=%u guard=%u unwritten=%u point_diff=%u point_max=%u elapsed_ns=%llu\n",
            id,plan.count,wraps,diff,bad,maxerr,guard,miss,pdiff,pmax,(unsigned long long)(retired-start));
        if(bad || miss || guard || pmax>2)pass=false;
        if(guard || miss){
            __atomic_store_n(&manet_z2_state,4,__ATOMIC_RELEASE);
            return false;
        }
    }
    __atomic_store_n(&manet_z2_state,pass?3u:4u,__ATOMIC_RELEASE);
    return true;
}
#endif
