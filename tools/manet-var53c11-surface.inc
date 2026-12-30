/* A private held surface. Never publish its ID to a client or give the CP
 * fence numbers to BoardGPU, which owns a different submission timeline. */
static MiniIOSurface *c11Surface;
extern "C" uintptr_t manet_c11_create(void);
extern "C" unsigned manet_c11_read(volatile uint32_t *,unsigned,unsigned *);
extern "C" uintptr_t manet_c11_create(void)
{
    if(c11Surface)return 0;
    MiniIOSurface *s=MiniIOSurfaceCreateSimple(828,4,0x42475241);
    if(!s)return 0;
    if(s->client || !s->memory || s->info.pixelFormat!=0x42475241 ||
       s->info.width!=828 || s->info.height!=4 || s->info.bytesPerRow!=3328 ||
       s->info.bytesPerElement!=4 || s->info.planeCount || s->info.offset ||
       !s->holds(0,8192) || !s->pixels() || ((uintptr_t)s->pixels()&16383) ||
       s->drawn || s->shownReading){
        MiniIOSurfaceDrop(s);
        return 0;
    }
    c11Surface=s;
    volatile uint32_t *p=(volatile uint32_t *)s->pixels();
    for(unsigned i=0;i<2048;i++)p[i]=0xc1100000u+i;
    for(unsigned i=0;i<2048;i+=16)__asm__ volatile("dc civac, %0"::"r"(p+i):"memory");
    __asm__ volatile("dsb sy":::"memory");
    return (uintptr_t)p;
}
extern "C" unsigned manet_c11_read(volatile uint32_t *done,unsigned expected,unsigned *digest)
{
    MiniIOSurface *s=c11Surface;
    if(!s || !done || !digest || !expected || s->drawn || s->shownReading)return 0;
    if(*done!=expected)return 2;
    __asm__ volatile("dsb sy":::"memory");
    if(!MiniIOSurfaceDrawn(s,0))return 0;
    OSIncrementAtomic((volatile SInt32 *)&s->shownReading);
    volatile uint32_t *p=(volatile uint32_t *)s->pixels();
    for(unsigned i=0;i<2048;i+=16)__asm__ volatile("dc civac, %0"::"r"(p+i):"memory");
    __asm__ volatile("dsb sy":::"memory");
    unsigned h=2166136261u;
    for(unsigned i=0;i<1664;i++)h=(h^p[i])*16777619u;
    bool good=*done==expected && s->shownReading==1;
    OSDecrementAtomic((volatile SInt32 *)&s->shownReading);
    *digest=h;
    return good && !s->shownReading;
}
