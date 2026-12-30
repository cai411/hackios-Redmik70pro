/* Three pairs, six doorbells. Keep the c22d ring footprint: 7 NOP words,
 * 32 packets and six events. Only reuse a pair after both markers, RPTR
 * and a complete readback. No additional user or physical mappings. */
static unsigned c23_mask(unsigned b,unsigned j)
{
    if(!b)return 0;
    return b==1?(j?0x00aaaaaau:0x00555555u):(j?0x00333333u:0x00ccccccu);
}
static bool c22_copy(struct b5f_state *a,uint32_t *ring,volatile uint32_t *src,volatile uint32_t *dst)
{
    volatile uint32_t *out[2]={dst,(volatile uint32_t *)c11_va[1]};
    volatile uint32_t *gx=x5_gx;
    if(c22_state(0)!=3 || c22_state(1)!=3 || !src || !dst || !out[1] ||
       src==dst || src==out[1] || dst==out[1] || c53_result[193])return false;
    unsigned pos=160,prev=40,changed=0;
    for(unsigned b=0;b<3;b++){
        unsigned rows=b?8:16,half=rows*832,mid=pos+3*rows+5;
        unsigned first=0x2301+2*b,last=b==2?5:first+1;
        if(!c53_ready(a) || gx[0x806]!=prev || gx[0x807]!=prev ||
           c53_result[1]!=(b?first-1:4) || c53_result[193] || gx[0x201])return false;
        uint64_t begin=c22_now();
        if(!b){
            ring[153]=c53_pkt(0x10,6);
            memset(ring+154,0,6*4);
            c13_sync(src);
        }
        for(unsigned j=0;j<2;j++){
            unsigned base=j*C22_WORDS,mask=c23_mask(b,j);
            if(!b)c13_sync(out[j]);
            for(unsigned y=0;y<rows;y++){
                unsigned at=base+832*y;
                if(b){
                    for(unsigned x=0;x<828;x++)src[at+x]=c22[j].ref[y][x]^mask;
                }else{
                    memcpy((void *)(src+at),c22[j].ref[y],3312);
                    for(unsigned x=828;x<832;x++)src[at+x]=c22_word(at+x);
                }
            }
            if(!b){
                for(unsigned i=0;i<half;i++)out[j][i]=~src[base+i];
                for(unsigned i=half;i<28672;i++)out[j][i]=0xc1100000u+i;
                c13_sync(out[j]);
            }
            for(unsigned k=0;k<rows/2;k++){
                c6a_copy(ring+pos,0x61082000+4*base+6656*k,0x6104a000+114688*j+6656*k);
                ring[pos+1]=1664;
                pos+=6;
            }
            ring[pos++]=c53_pkt(0x46,4);ring[pos++]=0x08000031;
            ring[pos++]=j?0x61048004:0x61048304;ring[pos++]=0;ring[pos++]=j?last:first;
        }
        if(pos!=mid+3*rows+5 || pos>382)return false;
        if(!b){
            c13_sync(src);
            for(unsigned i=0;i<26624;i++)
                if(out[i/C22_WORDS][i%C22_WORDS]!=~src[i])return false;
        }
#ifndef B53_HOST
        if(b)for(unsigned j=0;j<2;j++)
            FlushPoC_DcacheRegion((vm_offset_t)(src+j*C22_WORDS),half*4);
        FlushPoC_DcacheRegion((vm_offset_t)(ring+prev),(pos-prev)*4);
#endif
        b53_fence(NULL);
        if(!c53_ready(a))return false;
        uint64_t kick=c22_now();
        c53_put(gx+0x807,mid);
        unsigned pending=c53_result[193]==0;
        c53_put(gx+0x807,pos);
        uint64_t posted=c22_now(),retired=0;
#ifdef B53_HOST
        if(b<2)c23_emulate(gx,c53_result,ring,b);
        else if(!c13_wait(a,pos,5,NULL))return false;
        retired=c22_now();
#else
        for(unsigned n=0;n<2000;n++){
            b53_fence(NULL);
            if(c53_result[1]==last && gx[0x806]==pos){retired=c22_now();break;}
            if(!c53_ready(a))return false;
            if(n>=32)f5_wait();
        }
        if(b==2 && !c13_wait(a,pos,5,NULL))return false;
#endif
        b53_fence(NULL);
        for(unsigned n=0;n<100 && c53_result[193]!=first;n++){
            if(!c53_ready(a))return false;
            f5_wait();
            b53_fence(NULL);
        }
        if(!retired || !c53_ready(a) || gx[0x806]!=pos || gx[0x807]!=pos ||
           gx[0x201] || gx[GEN7_CP_HW_FAULT] || gx[GEN7_CP_INTERRUPT_STATUS] ||
           gx[GEN7_CP_PROTECT_STATUS] || c53_result[1]!=last || c53_result[193]!=first){
            hakios_say("manet-gpu: c23 stop=%u first=%#x last=%#x r=%u w=%u\n",
                b,c53_result[193],c53_result[1],gx[0x806],gx[0x807]);
            return false;
        }
        c53_result[193]=0;
        b53_fence(NULL);
        if(c53_result[193])return false;
        uint64_t check=c22_now();
        c13_sync(src);
        unsigned errors=0,pad=0,guards=0,kept=0;
        for(unsigned j=0;j<2;j++){
            c13_sync(out[j]);
            for(unsigned i=0;i<C22_WORDS;i++){
                unsigned n=j*C22_WORDS+i,v=c22_word(n);
                if(!b && j && i%832<828 && v!=c22_word(i))changed++;
                if(i<half && i%832<828)v^=c23_mask(b,j);
                if(src[n]!=v || out[j][i]!=v){
                    if(i%832>=828)pad++;
                    else if(i>=half)kept++;
                    else errors++;
                }
            }
            for(unsigned i=C22_WORDS;i<28672;i++)guards+=out[j][i]!=0xc1100000u+i;
        }
        for(unsigned i=26624;i<28672;i++)guards+=src[i]!=0xc1100000u+i;
        uint64_t end=c22_now();
        hakios_say("manet-gpu: c23 batch=%u rows=%u mid=%u end=%u marks=%#x/%#x pending=%u errors=%u kept=%u pad=%u guards=%u\n",
            b,rows,mid,pos,first,last,pending,errors,kept,pad,guards);
        hakios_say("manet-gpu: c23 ns=%u stage=%llu post=%llu retired=%llu verify=%llu\n",
            b,(unsigned long long)(kick-begin),(unsigned long long)(posted-kick),
            (unsigned long long)(retired-kick),(unsigned long long)(end-check));
        if(errors || kept || pad || guards || !c53_ready(a))return false;
        prev=pos;
    }
    for(unsigned j=0;j<2;j++){
        struct c22_slot *s=&c22[j];
        hakios_say("manet-gpu: c23 slot=%u shown=%u sid=%u stride=%u capture=%llu\n",
            j,s->frame,s->sid,s->stride,(unsigned long long)s->capture);
        memset(s->ref,0,sizeof(s->ref));
        __atomic_store_n(&s->state,4,__ATOMIC_RELEASE);
    }
    hakios_say("manet-gpu: c23 pairs=3 jobs=6 raw=26496 transformed=26496 changed=%u\n",changed);
    return pos==382;
}
