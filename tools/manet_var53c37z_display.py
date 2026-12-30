"""Snapshot one known layout, compute the reference off the rendering thread."""
from pathlib import Path
C=r"""
static unsigned z_state;
static uint8_t z_mask[MANET_Y2_SRC_N];
static uint32_t z_ref[MANET_Y2_OUT_N];
static unsigned z_axis(unsigned i,unsigned n,unsigned m){
    unsigned t=((2*i+1)*n<<15)/m,last=(n-1)<<16;
    return t<=32768 ? 0 : (t-32768>last ? last : t-32768);
}
static void z_compute(void *arg){
    int fd=(int)(intptr_t)arg;
    uint64_t start=mach_absolute_time();
    unsigned lo=255,hi=0;
    for(unsigned j=0;j<MANET_Y2_OH;j++){
        unsigned v=z_axis(j,MANET_Y2_H,MANET_Y2_OH),y=v>>16,fy=v&65535;
        unsigned dy=y+1<MANET_Y2_H ? MANET_Y2_W : 0;
        for(unsigned i=0;i<MANET_Y2_OW;i++){
            unsigned u=z_axis(i,MANET_Y2_W,MANET_Y2_OW),x=u>>16,fx=u&65535;
            unsigned dx=x+1<MANET_Y2_W;
            const uint8_t *p=z_mask+y*MANET_Y2_W+x;
            uint64_t a=p[0]*(65536-fx)+p[dx]*fx;
            uint64_t b=p[dy]*(65536-fx)+p[dy+dx]*fx;
            unsigned val=(a*(65536-fy)+b*fy+0x80000000ULL)>>32;
            z_ref[j*MANET_Y2_OW+i]=val*0x01010101u;
            if(val<lo)lo=val;
            if(val>hi)hi=val;
        }
    }
    unsigned ns=(unsigned)((mach_absolute_time()-start)*timebase.numer/timebase.denom);
    struct manet_y2_desc d={MANET_Y2_MAGIC,MANET_Y2_W,MANET_Y2_H,MANET_Y2_OW,MANET_Y2_OH,
        0,ns,0,(uintptr_t)z_mask,(uintptr_t)z_ref,start};
    int rc=ioctl(fd,_IOW('H',39,struct manet_y2_desc),&d);
    say("manet-y2: stage rc=%d err=%d min=%u max=%u ns=%u\n",rc,rc?errno:0,lo,hi,ns);
    close(fd);
}
static void z_submit(int device){
    unsigned ready=2;
    if(!__atomic_compare_exchange_n(&z_state,&ready,3,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))return;
    int fd=dup(device);
    if(fd<0){__atomic_store_n(&z_state,2,__ATOMIC_RELEASE);return;}
    dispatch_async_f(dispatch_get_global_queue(QOS_CLASS_DEFAULT,0),(void *)(intptr_t)fd,z_compute);
}
"""
SNAP=r"""
                unsigned empty=0;
                if(r.src && r.stride==256 && r.count==256 &&
                   r.w==((MANET_Y2_W<<16)-1) && r.h==((MANET_Y2_H<<16)-1) &&
                   __atomic_compare_exchange_n(&z_state,&empty,1,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE)){
                    for(unsigned j=0;j<MANET_Y2_H;j++)
                        memcpy(z_mask+j*MANET_Y2_W,(const uint8_t *)(uintptr_t)r.src+j*256,MANET_Y2_W);
                    __atomic_store_n(&z_state,2,__ATOMIC_RELEASE);
                }
"""
def stage(s, immediate=False):
    header=Path(__file__).with_name('manet-var53c37z-y2.h').read_text()
    for key,block in [('static void manet_y1_touch(unsigned, unsigned);','static void z_submit(int);\n'),
                      ('manet_y1_touch(t.type, t.finger);','z_submit(device);\n            '),
                      ('enum { Y1_N',header+'\n'+C),('                y1_recs[slot] = r;',SNAP)]:
        if s.count(key)!=1: raise ValueError(key)
        s=s.replace(key,block+key)
    if immediate:
        a=s.index('static void z_submit(int device){')
        b=s.index('enum { Y1_N',a)
        s=s[:a]+"""static int z_fd=-1;
static void z_submit(int device){
    __atomic_store_n(&z_fd,device,__ATOMIC_RELEASE);
}
"""+s[b:]
        s=s.replace('    close(fd);','    __atomic_store_n(&z_state,rc?4:3,__ATOMIC_RELEASE);')
        s=s.replace('unsigned empty=0;',r"""unsigned empty=0;
                if(!slot) say("manet-y2: layout w=%u h=%u stride=%llu count=%u\n",
                    r.w,r.h,(unsigned long long)r.stride,r.count);""")
        s=s.replace('r.stride==256 && r.count==256','r.stride>=MANET_Y2_W && r.stride<=4096 && r.count')
        s=s.replace('r.src+j*256','r.src+j*r.stride')
        s=s.replace('__atomic_store_n(&z_state,2,__ATOMIC_RELEASE);',r"""__atomic_store_n(&z_state,2,__ATOMIC_RELEASE);
                    int fd=__atomic_load_n(&z_fd,__ATOMIC_ACQUIRE);
                    dispatch_async_f(dispatch_get_global_queue(QOS_CLASS_DEFAULT,0),(void *)(intptr_t)fd,z_compute);""")
        s=s.replace('    unsigned total = __atomic_load_n(&y1_n',r"""    say("manet-y2: captured state=%u\n",__atomic_load_n(&z_state,__ATOMIC_ACQUIRE));
    unsigned total = __atomic_load_n(&y1_n""")
    # Drop the y-only stack trace to fit the existing APFS extent.
    a=s.index('                r.lr = (uint64_t)')
    b=s.index('                if (sd)',a)
    s=s[:a]+s[b:]
    a=s.index('                if (dst && count)',a)
    b=s.index('                unsigned empty=0;',a)
    s=s[:a]+s[b:]
    a=s.index('    for (unsigned i = 0; i < n; i++)',s.index('manet_y1_dump(void *unused)'))
    b=s.index('\n}\n\nstatic void',a)
    return s[:a]+s[b:]
