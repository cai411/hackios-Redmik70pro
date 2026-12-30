"""Capture one native A8 row after synchronous completion, before returning to CA."""
from pathlib import Path

C=r"""
#include <math.h>
static int z2_fd=-1;
static struct z2_row z2_data;
static unsigned z2_state,z2_nonflat,z2_mode,z2_count,z2_reject;

static void z2_send(void *arg){
    struct z2_desc d={MANET_Z2_MAGIC,sizeof(z2_data),(uintptr_t)&z2_data};
    int rc=ioctl((int)(intptr_t)arg,_IOW('H',40,struct z2_desc),&d);
    int err=rc?errno:0;
    __atomic_store_n(&z2_state,rc?4:3,__ATOMIC_RELEASE);
    say("manet-z2: stage rc=%d err=%d bytes=%u\n",rc,err,d.bytes);
}
static uint32_t z2_coord(float p,unsigned n){
    if(!(p>32768.f))return 0;
    if(p>=(float)((n-1)*65536+32768))return (n-1)*256;
    return ((unsigned)p-32768)>>8;
}
static float z2_float(const uint8_t *s,unsigned at){
    float f; memcpy(&f,s+at,4);return f;
}
static void z2_capture(const uint8_t *sd, unsigned count, const uint32_t *dst, unsigned seq){
    if(!sd || !dst || count!=Z2_N || __atomic_load_n(&z2_state,__ATOMIC_ACQUIRE))return;
    const uint8_t *info=0,*v=0,*dv=0,*mask=0;
    memcpy(&info,sd,8);
    if(!info)return;
    unsigned mode=sd[48];
    __atomic_store_n(&z2_mode,mode,__ATOMIC_RELAXED);
    uint32_t limit[2];
    uint64_t pitch;
    memcpy(limit,info+32,8);
    memcpy(&pitch,info+16,8);
    memcpy(&mask,info,8);
    if(!mask || pitch!=256 || limit[0]!=Z2_W*65536-1 || limit[1]!=Z2_H*65536-1){
        __atomic_fetch_add(&z2_reject,1,__ATOMIC_RELAXED);return;
    }
    unsigned lo=255,hi=0;
    for(unsigned i=0;i<count;i++){
        unsigned k=dst[i]&255;
        if(k<lo)lo=k;
        if(k>hi)hi=k;
    }
    if(hi==lo)return;
    __atomic_fetch_add(&z2_nonflat,1,__ATOMIC_RELAXED);
    if(hi-lo<16 && seq<1024)return;
    memcpy(&v,sd+16,8);memcpy(&dv,sd+24,8);
    if(!v || !dv)return;
    unsigned idle=0;
    if(!__atomic_compare_exchange_n(&z2_state,&idle,1,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))return;
    memcpy(z2_data.native,dst,sizeof(z2_data.native));
    for(unsigned j=0;j<Z2_H;j++)memcpy(z2_data.mask+j*Z2_W,mask+j*pitch,Z2_W);
    uint32_t q[4];memcpy(q,sd+52,sizeof(q));
    uint32_t x=q[0],y=q[2];
    float w=z2_float(v,12),dw=z2_float(dv,12);
    unsigned mismatch=0,frac=0;
    for(unsigned i=0;i<Z2_N;i++,x+=q[1],y+=q[3],w+=dw){
        if(!isfinite(w) || w==0.f)goto invalid;
        float inv=1.f/w;
        float u=truncf((float)(int32_t)x*inv), t=truncf((float)(int32_t)y*inv);
        if(!isfinite(u)||!isfinite(t))goto invalid;
        if(mode==5){
            u=fmaxf(z2_float(sd,84)*limit[0],fminf(u,z2_float(sd,92)*limit[0]));
            t=fmaxf(z2_float(sd,88)*limit[1],fminf(t,z2_float(sd,96)*limit[1]));
        }else if(mode==3){
            u*=z2_float(info,40)/65536.f;t*=z2_float(info,44)/65536.f;
            u=fmaf(z2_float(sd,84),fminf(u-floorf(u),0x1.fffffep-1f),z2_float(sd,92))*(Z2_W*65536.f);
            t=fmaf(z2_float(sd,88),fminf(t-floorf(t),0x1.fffffep-1f),z2_float(sd,96))*(Z2_H*65536.f);
        }else if(mode==1 || mode==2){
            u*=z2_float(info,40);t*=z2_float(info,44);
            if(mode==1){
                float a=u*u+t*t,b=fmaxf(a,1.e-5f);
                __asm__("frsqrte %s0, %s1":"=w"(b):"w"(b));
                u=a*b*(Z2_W*65536.f);
            }else{
                u=fmaf(atan2f(t,u),-10430.3779296875f,32768.f)*Z2_W;
            }
            t=Z2_H*32768.f;
        }
        if(!isfinite(u)||!isfinite(t))goto invalid;
        uint32_t uv=z2_coord(u,Z2_W)|(z2_coord(t,Z2_H)<<16);
        z2_data.uv[i]=uv;
        frac+=(uv&0x00ff00ffu)!=0;
        mismatch+=z2_model(z2_data.mask,uv)!=z2_data.native[i];
    }
    __atomic_store_n(&z2_state,2,__ATOMIC_RELEASE);
    say("manet-z2: native seq=%u mode=%u min=%u max=%u frac=%u model_diff=%u first=%x last=%x\n",
        seq,mode,lo,hi,frac,mismatch,z2_data.uv[0],z2_data.uv[255]);
    dispatch_async_f(dispatch_get_global_queue(QOS_CLASS_DEFAULT,0),
        (void *)(intptr_t)__atomic_load_n(&z2_fd,__ATOMIC_ACQUIRE),z2_send);
    return;
invalid:
    __atomic_store_n(&z2_state,0,__ATOMIC_RELEASE);
}
"""
def stage(s,wide=False,contrast=False):
    header=Path(__file__).with_name('manet-var53c37z2-row.h').read_text()
    def replace(a,b):
        nonlocal s
        if s.count(a)!=1:raise ValueError(a)
        s=s.replace(a,b)
    replace('static void manet_y1_touch(unsigned, unsigned);','static int z2_fd=-1;\nstatic void manet_y1_touch(unsigned, unsigned);')
    replace('manet_y1_touch(t.type, t.finger);','__atomic_store_n(&z2_fd,device,__ATOMIC_RELEASE);\n            manet_y1_touch(t.type, t.finger);')
    a=s.index('enum { Y1_N')
    b=s.index('/* referenced by the static trampoline',a)
    s=s[:a]+header+'\n'+C.replace('static int z2_fd=-1;','')+'\nstatic unsigned y1_armed,y1_ups,y1_stop,y1_dumped;\n'+s[b:]
    a=s.index('    if (__atomic_load_n(&y1_armed',s.index('manet_y1_sampler(const void'))
    b=s.index('    ((void (*)(const void *',a)
    s=s[:a]+s[b:]
    key='        (sd, count, dst, a, b);'
    replace(key,key+"""
    if(__atomic_load_n(&y1_armed,__ATOMIC_ACQUIRE) && !__atomic_load_n(&y1_stop,__ATOMIC_ACQUIRE)){
        unsigned seq=__atomic_add_fetch(&z2_count,1,__ATOMIC_RELAXED);
        if(seq<=4096)z2_capture(sd,count,dst,seq);
    }""")
    a=s.index('    unsigned total = __atomic_load_n(&y1_n')
    b=s.index('\n}\n\nstatic void',a)
    s=s[:a]+r"""    say("manet-z2: done calls=%u mode=%u nonflat=%u reject=%u state=%u\n",
        __atomic_load_n(&z2_count,__ATOMIC_RELAXED),__atomic_load_n(&z2_mode,__ATOMIC_RELAXED),
        __atomic_load_n(&z2_nonflat,__ATOMIC_RELAXED),__atomic_load_n(&z2_reject,__ATOMIC_RELAXED),
        __atomic_load_n(&z2_state,__ATOMIC_ACQUIRE));"""+s[b:]

    if wide:
        s=widen(s)
    if contrast:
        s=strong(s)
    return s

def widen(s):
    """Allow a full gesture window and other native dimensions. Copy only
    original texels, keeping fractional UVs and native outputs untouched."""
    def edit(key,replacement):
        nonlocal s
        if s.count(key)!=1:raise ValueError(key)
        s=s.replace(key,replacement)
    edit('if(seq<=4096)z2_capture','if(seq<=262144)z2_capture')
    edit('if(!sd || !dst || count!=Z2_N ||','if(!sd || !dst || count<Z2_N ||')
    edit('static unsigned z2_state,','static unsigned z2_full,z2_flat,z2_invalid;\nstatic unsigned z2_state,')
    edit('    if(!mask || pitch!=256 || limit[0]!=Z2_W*65536-1 || limit[1]!=Z2_H*65536-1){',r"""
    unsigned width=(limit[0]>>16)+1,height=(limit[1]>>16)+1;
    unsigned nth=__atomic_add_fetch(&z2_full,1,__ATOMIC_RELAXED);
    if(nth==1 || nth==2049 || nth==4097)
        say("manet-z2: layout seq=%u w=%u h=%u pitch=%llu count=%u mode=%u\n",
            seq,width,height,(unsigned long long)pitch,count,mode);
    if(!mask || width>4096 || height>4096 || pitch<width || pitch>8192 ||
        (limit[0]&65535u)!=65535u || (limit[1]&65535u)!=65535u){""")
    edit('i<count;i++){\n        unsigned k=dst','i<Z2_N;i++){\n        unsigned k=dst')
    edit('    if(hi==lo)return;','    if(hi==lo){__atomic_fetch_add(&z2_flat,1,__ATOMIC_RELAXED);return;}')
    edit('    for(unsigned j=0;j<Z2_H;j++)memcpy(z2_data.mask+j*Z2_W,mask+j*pitch,Z2_W);',r"""
    unsigned packed=width>Z2_W || height>Z2_H;
    memset(z2_data.mask,0,sizeof(z2_data.mask));
    if(!packed)for(unsigned j=0;j<height;j++)
        memcpy(z2_data.mask+j*Z2_W,mask+j*pitch,width);
    unsigned firstx=0,firsty=0,lastx=0,lasty=0;""")
    for old,new in [('Z2_W*65536.f','width*65536.f'),('Z2_H*65536.f','height*65536.f'),
                    ('32768.f)*Z2_W','32768.f)*width'),('Z2_H*32768.f','height*32768.f')]:
        s=s.replace(old,new)
    edit('        uint32_t uv=z2_coord(u,Z2_W)|(z2_coord(t,Z2_H)<<16);',r"""
        unsigned tx=z2_coord(u,width),ty=z2_coord(t,height);
        if(!i){firstx=tx;firsty=ty;}
        lastx=tx;lasty=ty;
        if(packed){
            unsigned sx=tx>>8,sy=ty>>8,dx=sx+1<width,dy=sy+1<height;
            unsigned ax=2*(i%16),ay=2*(i/16);
            const uint8_t *from=mask+sy*pitch+sx;
            uint8_t *to=z2_data.mask+ay*Z2_W+ax;
            to[0]=from[0];to[1]=from[dx];
            to[Z2_W]=from[dy*pitch];to[Z2_W+1]=from[dy*pitch+dx];
            tx=(ax<<8)|(tx&255);ty=(ay<<8)|(ty&255);
        }
        uint32_t uv=tx|(ty<<16);""")
    edit('    __atomic_store_n(&z2_state,2,__ATOMIC_RELEASE);',r"""
    say("manet-z2: source w=%u h=%u stride=%llu packed=%u x0=%u y0=%u x1=%u y1=%u\n",
        width,height,(unsigned long long)pitch,packed,firstx,firsty,lastx,lasty);
    __atomic_store_n(&z2_state,2,__ATOMIC_RELEASE);""")
    edit('invalid:\n    __atomic_store_n(&z2_state,0,','invalid:\n    __atomic_fetch_add(&z2_invalid,1,__ATOMIC_RELAXED);\n    __atomic_store_n(&z2_state,0,')
    edit('    say("manet-z2: done calls=',r"""    say("manet-z2: filter full=%u flat=%u invalid=%u\n",__atomic_load_n(&z2_full,__ATOMIC_RELAXED),
        __atomic_load_n(&z2_flat,__ATOMIC_RELAXED),__atomic_load_n(&z2_invalid,__ATOMIC_RELAXED));
    say("manet-z2: done calls=""")
    return s

def strong(s):
    """Rank by native range only. Never select on CPU-model or GPU agreement."""
    def edit(k,v):
        nonlocal s
        if s.count(k)!=1:raise ValueError(k)
        s=s.replace(k,v)
    edit('static void manet_y1_touch(unsigned, unsigned);',
         'static void z2_flush(void *unused);\nstatic void manet_y1_touch(unsigned, unsigned);')
    edit('    if(hi-lo<16 && seq<1024)return;',r"""    if(hi-lo<=__atomic_load_n(&z2_best,__ATOMIC_ACQUIRE))return;""")
    edit('    memcpy(z2_data.native,dst,sizeof(z2_data.native));',r"""    if(hi-lo<=__atomic_load_n(&z2_best,__ATOMIC_ACQUIRE)){
        __atomic_store_n(&z2_state,0,__ATOMIC_RELEASE);
        return;
    }
    memcpy(z2_data.native,dst,sizeof(z2_data.native));""")
    edit('static unsigned z2_full,',r"""static unsigned z2_best;
static struct z2_row z2_selected;
struct z2_choice {
    unsigned seq,mode,lo,hi,frac,mismatch,width,height,pitch,packed,x0,y0,x1,y1;
};
static struct z2_choice z2_choice;
static unsigned z2_full,""")
    edit('d={MANET_Z2_MAGIC,sizeof(z2_data),(uintptr_t)&z2_data}', 'd={MANET_Z2_MAGIC,sizeof(z2_selected),(uintptr_t)&z2_selected}')
    edit('            if (ups >= 4)\n                manet_y1_dump(NULL);',r"""            if(ups==3)z2_flush(NULL);
            if (ups >= 4){
                z2_flush(NULL);
                manet_y1_dump(NULL);
            }""")
    a=s.index('    say("manet-z2: source w=')
    b=s.index('    return;\ninvalid:',a)
    s=s[:a]+r"""    memcpy(&z2_selected,&z2_data,sizeof(z2_data));
    z2_choice=(struct z2_choice){seq,mode,lo,hi,frac,mismatch,width,height,(unsigned)pitch,packed,firstx,firsty,lastx,lasty};
    __atomic_store_n(&z2_best,hi-lo,__ATOMIC_RELEASE);
    __atomic_store_n(&z2_state,0,__ATOMIC_RELEASE);
    if(hi-lo>=192)z2_flush(NULL);
"""+s[b:]
    k='static unsigned y1_armed,y1_ups,y1_stop,y1_dumped;'
    edit(k,r"""static void z2_flush(void *unused){
    (void)unused;
    if(!__atomic_load_n(&z2_best,__ATOMIC_ACQUIRE))return;
    unsigned idle=0;
    if(!__atomic_compare_exchange_n(&z2_state,&idle,2,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))return;
    struct z2_choice c=z2_choice;
    say("manet-z2: source w=%u h=%u stride=%u packed=%u x0=%u y0=%u x1=%u y1=%u\n",
        c.width,c.height,c.pitch,c.packed,c.x0,c.y0,c.x1,c.y1);
    say("manet-z2: native seq=%u mode=%u min=%u max=%u frac=%u model_diff=%u first=%x last=%x\n",
        c.seq,c.mode,c.lo,c.hi,c.frac,c.mismatch,z2_selected.uv[0],z2_selected.uv[255]);
    unsigned levels[256]={0},distinct=0;
    for(unsigned i=0;i<Z2_N;i++)distinct+=levels[z2_selected.native[i]&255]++==0;
    say("manet-z2: range span=%u levels=%u\n",c.hi-c.lo,distinct);
    dispatch_async_f(dispatch_get_global_queue(QOS_CLASS_DEFAULT,0),
        (void *)(intptr_t)__atomic_load_n(&z2_fd,__ATOMIC_ACQUIRE),z2_send);
}
"""+k)
    return s
