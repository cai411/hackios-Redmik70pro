extern "C" bool manet_c12_track(MiniIOSurface *,MiniIOSurface *,volatile uint32_t *,unsigned);
extern "C" unsigned manet_c12_poll(unsigned);
extern "C" unsigned manet_c12_swap(volatile uint32_t *,unsigned,unsigned *,unsigned);
static unsigned c12Front=2,c12Hash,c12Pending;

static unsigned c12_digest(MiniIOSurface *s)
{
    volatile uint32_t *p=(volatile uint32_t *)s->pixels();
    for(unsigned i=0;i<2048;i+=16)__asm__ volatile("dc civac, %0"::"r"(p+i):"memory");
    __asm__ volatile("dsb sy":::"memory");
    unsigned h=2166136261u;
    for(unsigned i=0;i<1664;i++)h=(h^p[i])*16777619u;
    return h;
}
extern "C" unsigned manet_c12_poll(unsigned seq)
{
    if(!seq || seq!=c12Pending)return 0;
    return MiniIOSurfaceDrawn(c12Surf[((seq-7)/2)&1],0);
}
extern "C" unsigned manet_c12_swap(volatile uint32_t *done,unsigned seq,unsigned *digest,unsigned commit)
{
    unsigned i=((seq-7)/2)&1;
    MiniIOSurface *s=c12Surf[i];
    if(!s || !done || !digest || i==c12Front || s->shownReading || s->drawn)return 0;
    if(!commit){
        if(c12Pending || !manet_c12_track(c12Surf[0],c12Surf[1],done,seq))return 0;
        c12Pending=seq;
        if(manet_c12_poll(seq))return 0;
    }else if(!manet_c12_poll(seq) || *done!=seq)return 0;
    if(c12Front<2){
        MiniIOSurface *old=c12Surf[c12Front];
        if(old->shownReading!=1 || !MiniIOSurfaceDrawn(old,0) || c12_digest(old)!=c12Hash)return 0;
    }
    if(!commit)return 2;
    OSIncrementAtomic((volatile SInt32 *)&s->shownReading);
    unsigned h=c12_digest(s);
    if(*done!=seq || s->shownReading!=1 || h!=*digest){
        OSDecrementAtomic((volatile SInt32 *)&s->shownReading);
        return 0;
    }
    if(c12Front<2)OSDecrementAtomic((volatile SInt32 *)&c12Surf[c12Front]->shownReading);
    c12Front=i;c12Hash=h;c12Pending=0;
    return 1;
}
