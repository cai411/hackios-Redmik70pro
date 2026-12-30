"""Use direct copies for unfiltered 256-pixel rows during Control Center drags."""


def attach(parts):
    name='manet-z16e-render.inc'
    src=parts[name]

    def before(anchor, code):
        nonlocal src
        key=anchor.encode()
        if src.count(key)!=1:
            raise ValueError((name,anchor))
        src=src.replace(key,code.encode()+key)

    before('static void zc_dump(void){',r'''/* The statistics count completed CPU copies separately from reference rows. */
struct __attribute__((aligned(64))) c106_copy_stat {unsigned ticket,copied,checks;};
static struct c106_copy_stat c106_copy_stats[2];
static unsigned c106_copy_bad;
''')
    before('    unsigned rows=0,misses=0;',r'''    say("manet-z106c: copy1=%u copy2=%u checks=%u bad=%u\n",
        ZB_GET(c106_copy_stats[0].copied),ZB_GET(c106_copy_stats[1].copied),
        ZB_GET(c106_copy_stats[0].checks)+ZB_GET(c106_copy_stats[1].checks),ZB_GET(c106_copy_bad));
''')
    before('static void zd_sample(',r'''/* Only exact Q16 texel centres, no clamp, projection or fractional weights.
 * c78_view rejects wrapped ranges, bad pitches and overlap with the whole
 * texture. Keep the neighbour bounds required by the interior sampler. */
static int c106_copy(unsigned k,zd_sampler_fn ref,const uint8_t *sd,unsigned n,uint32_t *dst,unsigned flags){
    if((k!=1 && k!=2) || n!=256 || !sd || !dst || flags ||
       z22_word(sd+56)!=65536 || (z22_word(sd+52)&65535)!=32768 ||
       (z22_word(sd+60)&65535)!=32768 || ZB_GET(c76_held)!=4 ||
       !c23_window() || ZB_GET(c41_on) || ZB_GET(c78_fault) ||
       ZB_GET(c106_copy_bad) || ZB_GET(zc_reject[k]))return 0;
    struct z22_view v={0};
    if(!c78_view(&v,sd,n,dst,k) || v.key.x<32768 || v.y<32768 ||
       v.key.dx!=65536 || (v.key.x&65535)!=32768 || (v.y&65535)!=32768)return 0;
    unsigned x=(unsigned)v.key.x>>16,y=(unsigned)v.y>>16;
    if(x+n>v.key.w || y>=v.key.h || (k==1 && (x+n==v.key.w || y+1==v.key.h)))return 0;
    const uint8_t *row=v.src+y*v.stride+x*4;
    struct c106_copy_stat *s=&c106_copy_stats[k-1];
    unsigned ticket=ZB_ADD(s->ticket);
    /* Admit only after 32 completed native checks per kind. Concurrent
     * workers can take extra checks without waiting on the render thread. */
    if(ZB_GET(s->checks)<32 || !(ticket&255u)){
        ref(sd,n,dst,flags);
        if(memcmp(dst,row,1024)){
            ZB_SET(c106_copy_bad,1);
            ZB_SET(zc_reject[k],1);
        }
        __atomic_fetch_add(&s->checks,1,__ATOMIC_RELEASE);
    }else{
        memcpy(dst,row,1024);
        ZB_ADD(s->copied);
    }
    return 1;
}
''')
    before('    if(!ZB_GET(zc_reject[k]) && c78_sample(','''    if(group==2 && c106_copy(k,ref,sd,n,dst,flags))return;
''')
    parts[name]=src
    return parts
